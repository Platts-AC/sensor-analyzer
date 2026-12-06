// SENSOR SCRIPT 1 - 2026-12-06 - Initial multi-user Drive loader, Access + sensors enforcement, Settings tab
/**
 * Sensor Analyzer — Google Apps Script Backend
 *
 * Deployed from the owner's "Sensor Analyzer Control" Google Sheet:
 *   Execute as: Me (owner of the Readings folder)
 *   Who has access: Anyone
 *
 * Security model:
 *   - No IDs are hardcoded in this file. Both `readings_folder_id` and
 *     `google_client_id` are read from the `Settings` tab of this Sheet.
 *   - Every request requires a valid Google Sign-In ID token verified against
 *     Google's tokeninfo endpoint (aud === google_client_id, verified email).
 *   - Every request checks the `Access` tab live (email, name, role, active, sensors).
 *   - If `sensors` is a comma-separated list, only matching sensors are listed
 *     or returned (enforced in both `init` and `batch`).
 *   - Only `.csv` files directly inside `readings_folder_id` can ever be read.
 */

var ACCESS_TAB_NAME = "Access";
var SETTINGS_TAB_NAME = "Settings";
var SERVER_ONLY_SETTING_KEYS = {
  readings_folder_id: true
};
var TOKEN_CACHE_SECONDS = 300; // Cache Google token signature verification for 5 min (Access sheet is STILL checked live every call)
var MAX_BATCH_BYTES = 12 * 1024 * 1024; // Hard safety cap per batch response (~12 MB)

function doGet() {
  return jsonResponse_({
    ok: true,
    service: "Sensor Analyzer Apps Script",
    scriptVersion: "SENSOR SCRIPT 1",
    message: "Use POST with a Google Sign-In ID token."
  });
}

function doPost(e) {
  try {
    var rawBody = (e && e.postData && e.postData.contents) ? e.postData.contents : "";
    if (!rawBody) {
      return jsonResponse_({ ok: false, code: "BAD_REQUEST", error: "Empty request body." });
    }

    var req;
    try {
      req = JSON.parse(rawBody);
    } catch (parseErr) {
      return jsonResponse_({ ok: false, code: "BAD_REQUEST", error: "Invalid JSON payload." });
    }

    var action = String(req.action || "").trim().toLowerCase();
    var idToken = String(req.idToken || "").trim();
    if (!idToken) {
      return jsonResponse_({ ok: false, code: "UNAUTHORIZED", error: "Missing Google Sign-In token." });
    }

    // 1. Read Settings tab from the bound control Sheet (no IDs hardcoded in script)
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheetSettings = readSettingsTab_(ss);
    var readingsFolderId = String(sheetSettings.readings_folder_id || "").trim();
    var googleClientId = String(sheetSettings.google_client_id || "").trim();

    if (!readingsFolderId || !googleClientId) {
      return jsonResponse_({
        ok: false,
        code: "MISCONFIGURED",
        error: "Control sheet Settings tab must include readings_folder_id and google_client_id."
      });
    }

    // 2. Verify Google Sign-In ID token
    var tokenInfo = verifyGoogleIdToken_(idToken, googleClientId);
    if (!tokenInfo.ok) {
      return jsonResponse_({ ok: false, code: tokenInfo.code || "UNAUTHORIZED", error: tokenInfo.error });
    }

    // 3. Check Access tab live on EVERY request (revocation takes effect immediately)
    var user = findAccessUser_(ss, tokenInfo.email);
    if (!user) {
      return jsonResponse_({
        ok: false,
        code: "ACCESS_DENIED",
        error: "Access denied for " + tokenInfo.email + ". Ask the owner to add your email to the Access list."
      });
    }

    // Build client-safe Settings object (never expose readings_folder_id to viewers)
    var clientSettings = buildClientSettings_(sheetSettings);

    if (action === "init") {
      return handleInit_(readingsFolderId, user, clientSettings);
    }

    if (action === "batch") {
      var fileIds = Array.isArray(req.fileIds) ? req.fileIds : [];
      return handleBatch_(readingsFolderId, user, fileIds, clientSettings);
    }

    return jsonResponse_({ ok: false, code: "BAD_REQUEST", error: "Unknown action: " + action });
  } catch (err) {
    return jsonResponse_({
      ok: false,
      code: "SERVER_ERROR",
      error: "Script error: " + (err && err.message ? err.message : String(err))
    });
  }
}

function handleInit_(readingsFolderId, user, clientSettings) {
  var folder = DriveApp.getFolderById(readingsFolderId);
  var filesIter = folder.getFiles();
  var allowedFiles = [];

  while (filesIter.hasNext()) {
    var file = filesIter.next();
    if (file.isTrashed()) continue;
    var name = file.getName();
    if (!/\.csv$/i.test(name)) continue;

    var rawSensor = extractSensorName_(name);
    if (!isSensorAllowed_(user, rawSensor, clientSettings)) continue;

    allowedFiles.push({
      id: file.getId(),
      name: name,
      sensor: rawSensor,
      size: file.getSize(),
      modifiedTime: file.getLastUpdated().toISOString()
    });
  }

  allowedFiles.sort(function (a, b) {
    return a.name.localeCompare(b.name);
  });

  return jsonResponse_({
    ok: true,
    user: {
      email: user.email,
      name: user.name || user.email,
      role: user.role || "viewer",
      restrictedSensors: user.allowedSensors ? user.allowedSensors.slice() : null
    },
    settings: clientSettings,
    files: allowedFiles
  });
}

function handleBatch_(readingsFolderId, user, fileIds, clientSettings) {
  if (!fileIds.length) {
    return jsonResponse_({ ok: true, files: [] });
  }

  var results = [];
  var totalBytes = 0;
  var skipped = [];

  for (var i = 0; i < fileIds.length; i++) {
    var fid = String(fileIds[i] || "").trim();
    if (!fid) continue;

    var file;
    try {
      file = DriveApp.getFileById(fid);
    } catch (e) {
      skipped.push({ id: fid, reason: "File not found" });
      continue;
    }

    if (file.isTrashed()) {
      skipped.push({ id: fid, reason: "File trashed" });
      continue;
    }

    // Enforce file is directly inside the configured Readings folder
    if (!fileIsInFolder_(file, readingsFolderId)) {
      skipped.push({ id: fid, reason: "Outside Readings folder" });
      continue;
    }

    var name = file.getName();
    if (!/\.csv$/i.test(name)) {
      skipped.push({ id: fid, reason: "Not a CSV file" });
      continue;
    }

    // Re-enforce sensor allow-list on every file download
    var rawSensor = extractSensorName_(name);
    if (!isSensorAllowed_(user, rawSensor, clientSettings)) {
      skipped.push({ id: fid, reason: "Sensor not permitted" });
      continue;
    }

    var content = file.getBlob().getDataAsString("UTF-8");
    totalBytes += content.length;
    if (totalBytes > MAX_BATCH_BYTES && results.length > 0) {
      skipped.push({ id: fid, reason: "Batch size cap reached" });
      continue;
    }

    results.push({
      id: fid,
      name: name,
      content: content
    });
  }

  return jsonResponse_({
    ok: true,
    files: results,
    skipped: skipped
  });
}

/* ============================================================================
   AUTH & ACCESS HELPERS
   ============================================================================ */
function verifyGoogleIdToken_(idToken, expectedClientId) {
  var cacheKey = null;
  var cache = null;
  try {
    cache = CacheService.getScriptCache();
    cacheKey = "tok_" + computeSha256Hex_(idToken);
    var cached = cache.get(cacheKey);
    if (cached) {
      var parsedCache = JSON.parse(cached);
      if (parsedCache.aud === expectedClientId && parsedCache.expMs > Date.now()) {
        return { ok: true, email: parsedCache.email, name: parsedCache.name };
      }
    }
  } catch (ignoreCacheErr) {
    // Proceed without cache
  }

  var url = "https://oauth2.googleapis.com/tokeninfo?id_token=" + encodeURIComponent(idToken);
  var resp = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  var code = resp.getResponseCode();
  if (code !== 200) {
    return { ok: false, code: "TOKEN_EXPIRED", error: "Google sign-in expired or invalid. Please sign in again." };
  }

  var info = JSON.parse(resp.getContentText());
  if (String(info.aud || "") !== expectedClientId) {
    return { ok: false, code: "UNAUTHORIZED", error: "Sign-in token does not match this app's Client ID." };
  }

  var emailVerified = info.email_verified === true || String(info.email_verified).toLowerCase() === "true";
  var email = String(info.email || "").trim().toLowerCase();
  if (!email || !emailVerified) {
    return { ok: false, code: "UNAUTHORIZED", error: "Google account email is missing or not verified." };
  }

  var expMs = Number(info.exp || 0) * 1000;
  if (expMs && expMs <= Date.now()) {
    return { ok: false, code: "TOKEN_EXPIRED", error: "Google sign-in expired. Please sign in again." };
  }

  if (cache && cacheKey) {
    try {
      var ttl = TOKEN_CACHE_SECONDS;
      if (expMs) {
        var remainingSec = Math.floor((expMs - Date.now()) / 1000) - 5;
        if (remainingSec > 10 && remainingSec < ttl) ttl = remainingSec;
      }
      cache.put(cacheKey, JSON.stringify({
        email: email,
        name: String(info.name || ""),
        aud: expectedClientId,
        expMs: expMs || (Date.now() + ttl * 1000)
      }), ttl);
    } catch (ignorePutErr) {}
  }

  return { ok: true, email: email, name: String(info.name || "") };
}

function findAccessUser_(ss, emailLower) {
  var sheet = ss.getSheetByName(ACCESS_TAB_NAME);
  if (!sheet) {
    throw new Error("Missing '" + ACCESS_TAB_NAME + "' tab in control sheet.");
  }
  var values = sheet.getDataRange().getValues();
  if (values.length < 2) return null;

  var headerMap = {};
  for (var c = 0; c < values[0].length; c++) {
    var h = String(values[0][c] || "").trim().toLowerCase();
    if (h) headerMap[h] = c;
  }

  var emailCol = headerMap.email !== undefined ? headerMap.email : 0;
  var nameCol = headerMap.name !== undefined ? headerMap.name : 1;
  var roleCol = headerMap.role !== undefined ? headerMap.role : 2;
  var activeCol = headerMap.active;
  var sensorsCol = headerMap.sensors;

  for (var r = 1; r < values.length; r++) {
    var row = values[r];
    var rowEmail = String(row[emailCol] || "").trim().toLowerCase();
    if (!rowEmail || rowEmail !== emailLower) continue;

    // If an `active` column exists and is explicitly false/no/0/disabled, deny
    if (activeCol !== undefined) {
      var activeVal = String(row[activeCol] === undefined ? "" : row[activeCol]).trim().toLowerCase();
      if (activeVal === "no" || activeVal === "false" || activeVal === "0" || activeVal === "disabled" || activeVal === "inactive") {
        return null;
      }
    }

    var allowedSensors = null;
    if (sensorsCol !== undefined) {
      var rawList = String(row[sensorsCol] === undefined ? "" : row[sensorsCol]).trim();
      if (rawList) {
        var parsed = rawList.split(",")
          .map(function (s) { return s.trim(); })
          .filter(function (s) { return s.length > 0; });
        if (parsed.length > 0) allowedSensors = parsed;
      }
    }

    return {
      email: rowEmail,
      name: String(row[nameCol] || "").trim(),
      role: String(row[roleCol] || "viewer").trim(),
      allowedSensors: allowedSensors
    };
  }
  return null;
}

function readSettingsTab_(ss) {
  var sheet = ss.getSheetByName(SETTINGS_TAB_NAME);
  if (!sheet) {
    throw new Error("Missing '" + SETTINGS_TAB_NAME + "' tab in control sheet.");
  }
  var values = sheet.getDataRange().getValues();
  var out = {};
  if (values.length < 2) return out;

  var headerMap = {};
  for (var c = 0; c < values[0].length; c++) {
    var h = String(values[0][c] || "").trim().toLowerCase();
    if (h) headerMap[h] = c;
  }
  var keyCol = headerMap.key !== undefined ? headerMap.key : 0;
  var valCol = headerMap.value !== undefined ? headerMap.value : 1;

  for (var r = 1; r < values.length; r++) {
    var k = String(values[r][keyCol] === undefined ? "" : values[r][keyCol]).trim();
    if (!k) continue;
    var v = values[r][valCol];
    if (v === "" || v === null || v === undefined) continue;
    out[k] = typeof v === "string" ? v.trim() : v;
  }
  return out;
}

function buildClientSettings_(sheetSettings) {
  var out = {};
  var keys = Object.keys(sheetSettings);
  for (var i = 0; i < keys.length; i++) {
    var k = keys[i];
    if (SERVER_ONLY_SETTING_KEYS[k]) continue;
    out[k] = sheetSettings[k];
  }
  return out;
}

function extractSensorName_(fileName) {
  var base = String(fileName || "").replace(/^.*[\\/]/, "");
  var idx = base.toLowerCase().indexOf("_export_");
  if (idx > 0) return base.slice(0, idx).trim();
  return base.replace(/\.csv$/i, "").trim() || "Sensor";
}

function isSensorAllowed_(user, rawSensorName, clientSettings) {
  if (!user.allowedSensors || !user.allowedSensors.length) return true;
  var rawLower = String(rawSensorName || "").trim().toLowerCase();
  var mappedName = clientSettings && clientSettings["sensorNames." + rawSensorName]
    ? String(clientSettings["sensorNames." + rawSensorName]).trim().toLowerCase()
    : "";

  for (var i = 0; i < user.allowedSensors.length; i++) {
    var allowed = user.allowedSensors[i].toLowerCase();
    if (allowed === "*" || allowed === "all") return true;
    if (allowed === rawLower) return true;
    if (mappedName && allowed === mappedName) return true;
  }
  return false;
}

function fileIsInFolder_(file, targetFolderId) {
  var parents = file.getParents();
  while (parents.hasNext()) {
    if (parents.next().getId() === targetFolderId) return true;
  }
  return false;
}

function computeSha256Hex_(text) {
  var bytes = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, text, Utilities.Charset.UTF_8);
  var hex = [];
  for (var i = 0; i < bytes.length; i++) {
    var b = (bytes[i] + 256) % 256;
    hex.push((b < 16 ? "0" : "") + b.toString(16));
  }
  return hex.join("");
}

function jsonResponse_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
