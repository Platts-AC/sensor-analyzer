/**
 * Unit tests for apps-script/Code.gs using Node's vm sandbox with mocked
 * Google Apps Script globals (SpreadsheetApp, DriveApp, UrlFetchApp, etc.).
 *
 * Uses strictly made-up data and IDs. Run with:
 *   node tests/test_apps_script.js
 */

"use strict";

const assert = require("assert");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const CODE_PATH = path.resolve(__dirname, "..", "apps-script", "Code.gs");
const codeText = fs.readFileSync(CODE_PATH, "utf8");

// 1. Verify line 1 version header format
const firstLine = codeText.split(/\r?\n/)[0];
assert.match(
  firstLine,
  /^\/\/ SENSOR SCRIPT \d+ - \d{4}-\d{2}-\d{2} - .+/,
  `Line 1 of Code.gs must match '// SENSOR SCRIPT <n> - <date> - <what changed>', got: ${firstLine}`
);

// Mock Drive files (made-up only)
const READINGS_FOLDER_ID = "mock_readings_folder_123";
const OTHER_FOLDER_ID = "mock_private_other_folder_999";
const CLIENT_ID = "mock-client-123.apps.googleusercontent.com";

function makeMockFile(id, name, folderId, content, trashed) {
  return {
    getId: () => id,
    getName: () => name,
    isTrashed: () => Boolean(trashed),
    getSize: () => content.length,
    getLastUpdated: () => new Date("2026-01-02T12:00:00Z"),
    getBlob: () => ({ getDataAsString: () => content }),
    getParents: () => {
      let done = false;
      return {
        hasNext: () => !done,
        next: () => {
          done = true;
          return { getId: () => folderId };
        }
      };
    }
  };
}

const mockFilesById = {
  f_alpha_1: makeMockFile("f_alpha_1", "Test Alpha_export_20260101.csv", READINGS_FOLDER_ID, "CSV_ALPHA_1", false),
  f_beta_1: makeMockFile("f_beta_1", "Test Beta_export_20260101.csv", READINGS_FOLDER_ID, "CSV_BETA_1", false),
  f_notes: makeMockFile("f_notes", "notes.txt", READINGS_FOLDER_ID, "not csv", false),
  f_trashed: makeMockFile("f_trashed", "Test Gamma_export_20260101.csv", READINGS_FOLDER_ID, "TRASHED", true),
  f_secret: makeMockFile("f_secret", "Secret_export_20260101.csv", OTHER_FOLDER_ID, "OUTSIDE_FOLDER", false)
};

let accessRows = [
  ["email", "name", "role", "active", "sensors"],
  ["owner@example.com", "Owner", "admin", "yes", ""],
  ["viewer@example.com", "Alice Viewer", "viewer", "yes", "Test Alpha"],
  ["disabled@example.com", "Disabled User", "viewer", "no", ""]
];

const settingsRows = [
  ["key", "value"],
  ["readings_folder_id", READINGS_FOLDER_ID],
  ["google_client_id", CLIENT_ID],
  ["gap.listMinMinutes", 5],
  ["sensorNames.Test Alpha", "Hallway Alpha"]
];

const mockCacheStore = new Map();
const tokenMap = {
  tok_owner: { aud: CLIENT_ID, email: "owner@example.com", email_verified: "true", name: "Owner", exp: String(Math.floor(Date.now() / 1000) + 3600) },
  tok_viewer: { aud: CLIENT_ID, email: "viewer@example.com", email_verified: "true", name: "Alice", exp: String(Math.floor(Date.now() / 1000) + 3600) },
  tok_disabled: { aud: CLIENT_ID, email: "disabled@example.com", email_verified: "true", name: "Disabled", exp: String(Math.floor(Date.now() / 1000) + 3600) },
  tok_stranger: { aud: CLIENT_ID, email: "stranger@example.com", email_verified: "true", name: "Stranger", exp: String(Math.floor(Date.now() / 1000) + 3600) },
  tok_wrong_aud: { aud: "other-app.apps.googleusercontent.com", email: "owner@example.com", email_verified: "true", exp: String(Math.floor(Date.now() / 1000) + 3600) }
};

const sandbox = {
  SpreadsheetApp: {
    getActiveSpreadsheet: () => ({
      getSheetByName: (name) => {
        if (name === "Access") return { getDataRange: () => ({ getValues: () => accessRows }) };
        if (name === "Settings") return { getDataRange: () => ({ getValues: () => settingsRows }) };
        return null;
      }
    })
  },
  DriveApp: {
    getFolderById: (id) => {
      assert.strictEqual(id, READINGS_FOLDER_ID);
      const list = Object.values(mockFilesById).filter((f) => f.getParents().next().getId() === id);
      let idx = 0;
      return {
        getFiles: () => ({
          hasNext: () => idx < list.length,
          next: () => list[idx++]
        })
      };
    },
    getFileById: (id) => {
      if (!mockFilesById[id]) throw new Error("Not found");
      return mockFilesById[id];
    }
  },
  UrlFetchApp: {
    fetch: (url) => {
      const m = /id_token=([^&]+)/.exec(url);
      const tok = m ? decodeURIComponent(m[1]) : "";
      if (!tokenMap[tok]) {
        return { getResponseCode: () => 400, getContentText: () => '{"error":"invalid_token"}' };
      }
      return { getResponseCode: () => 200, getContentText: () => JSON.stringify(tokenMap[tok]) };
    }
  },
  CacheService: {
    getScriptCache: () => ({
      get: (k) => (mockCacheStore.has(k) ? mockCacheStore.get(k) : null),
      put: (k, v) => mockCacheStore.set(k, v)
    })
  },
  Utilities: {
    DigestAlgorithm: { SHA_256: "sha256" },
    Charset: { UTF_8: "utf8" },
    computeDigest: (_alg, text) => Array.from(crypto.createHash("sha256").update(text, "utf8").digest())
  },
  ContentService: {
    MimeType: { JSON: "application/json" },
    createTextOutput: (txt) => ({
      _text: txt,
      setMimeType() { return this; },
      getContent() { return this._text; }
    })
  },
  Date,
  Math,
  JSON,
  Object,
  Array,
  String,
  Number,
  Boolean,
  RegExp,
  Error,
  encodeURIComponent
};

vm.createContext(sandbox);
vm.runInContext(codeText, sandbox);

function post(payload) {
  const out = sandbox.doPost({ postData: { contents: JSON.stringify(payload) } });
  return JSON.parse(out.getContent());
}

// 2. Unauthorized / wrong audience / disabled / unknown user checks
const rWrongAud = post({ action: "init", idToken: "tok_wrong_aud" });
assert.strictEqual(rWrongAud.ok, false);
assert.strictEqual(rWrongAud.code, "UNAUTHORIZED");

const rStranger = post({ action: "init", idToken: "tok_stranger" });
assert.strictEqual(rStranger.ok, false);
assert.strictEqual(rStranger.code, "ACCESS_DENIED");

const rDisabled = post({ action: "init", idToken: "tok_disabled" });
assert.strictEqual(rDisabled.ok, false);
assert.strictEqual(rDisabled.code, "ACCESS_DENIED");

// 3. Owner (blank sensors column) sees ALL valid CSVs, ignores notes.txt & trashed CSV, and never leaks readings_folder_id
const rOwnerInit = post({ action: "init", idToken: "tok_owner" });
assert.strictEqual(rOwnerInit.ok, true);
assert.strictEqual(rOwnerInit.files.length, 2);
assert.deepStrictEqual(rOwnerInit.files.map((f) => f.id), ["f_alpha_1", "f_beta_1"]);
assert.strictEqual(rOwnerInit.settings.readings_folder_id, undefined, "Must never leak readings_folder_id to clients");
assert.strictEqual(rOwnerInit.settings["gap.listMinMinutes"], 5);

// 4. Owner batch request refuses file outside Readings folder
const rOwnerBatch = post({ action: "batch", idToken: "tok_owner", fileIds: ["f_alpha_1", "f_secret"] });
assert.strictEqual(rOwnerBatch.ok, true);
assert.deepStrictEqual(rOwnerBatch.files.map((f) => f.id), ["f_alpha_1"]);
assert.strictEqual(rOwnerBatch.skipped.length, 1);
assert.strictEqual(rOwnerBatch.skipped[0].reason, "Outside Readings folder");

// 5. Restricted viewer (sensors = "Test Alpha") sees ONLY Test Alpha in init AND cannot fetch Test Beta via batch!
const rViewerInit = post({ action: "init", idToken: "tok_viewer" });
assert.strictEqual(rViewerInit.ok, true);
assert.deepStrictEqual(rViewerInit.files.map((f) => f.id), ["f_alpha_1"]);
assert.deepStrictEqual(rViewerInit.user.restrictedSensors, ["Test Alpha"]);

const rViewerSneakyBatch = post({ action: "batch", idToken: "tok_viewer", fileIds: ["f_alpha_1", "f_beta_1"] });
assert.strictEqual(rViewerSneakyBatch.ok, true);
assert.deepStrictEqual(rViewerSneakyBatch.files.map((f) => f.id), ["f_alpha_1"]);
assert.strictEqual(rViewerSneakyBatch.skipped.length, 1);
assert.strictEqual(rViewerSneakyBatch.skipped[0].reason, "Sensor not permitted");

// 6. Live revocation: disabling viewer takes effect IMMEDIATELY even though token signature is cached
accessRows[2][3] = "no";
const rRevoked = post({ action: "batch", idToken: "tok_viewer", fileIds: ["f_alpha_1"] });
assert.strictEqual(rRevoked.ok, false);
assert.strictEqual(rRevoked.code, "ACCESS_DENIED");

console.log("ALL APPS SCRIPT UNIT TESTS PASSED (Code.gs)!");
