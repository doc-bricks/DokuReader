import { test, describe } from "node:test";
import assert from "node:assert/strict";

import {
  SCHEMA,
  STORAGE_KEYS,
  canonicalDocKey,
  parseLibrary,
  setRead,
  loadLibrarySnapshot
} from "../library.js";

describe("Bugsweep 2026-12-06: Companion topic/path alias deduplication & schema guards", () => {
  test("parseLibrary deduplicates alias document paths within the same topic and coalesces duplicate topic blocks", () => {
    const lib = parseLibrary({
      schema_version: SCHEMA,
      current_topic: "Forschung",
      topics: [
        {
          name: "Forschung",
          documents: [
            { path: "C:/Docs/Studie.pdf", filename: "Studie.pdf", extension: ".pdf", read: false },
            { path: "c:\\docs\\sub\\..\\Studie.pdf", filename: "Studie.pdf", extension: ".pdf", read: true }
          ]
        },
        {
          name: "Forschung",
          documents: [
            { path: "C:/Docs/Studie.pdf", filename: "Studie.pdf", extension: ".pdf", read: false },
            { path: "C:/Docs/Zweit.pdf", filename: "Zweit.pdf", extension: ".pdf", read: false, missing: true }
          ]
        },
        {
          name: "Privat",
          documents: [
            { path: "C:/Docs/Studie.pdf", filename: "Studie.pdf", extension: ".pdf", read: false }
          ]
        }
      ],
      totals: { topic_count: 99, document_count: 99, missing_documents: 99 }
    });

    assert.equal(lib.topics.length, 2);
    assert.equal(lib.topics[0].name, "Forschung");
    assert.equal(lib.topics[0].documents.length, 2);
    assert.equal(lib.topics[0].documents[0].read, true);
    assert.equal(lib.topics[1].name, "Privat");
    assert.equal(lib.topics[1].documents.length, 1);
    assert.equal(lib.topics[1].documents[0].read, false);
    assert.deepEqual(lib.totals, {
      topic_count: 2,
      document_count: 3,
      missing_documents: 1
    });

    // Root-'..' clamp & UNC host/share preservation
    assert.equal(canonicalDocKey("C:\\..\\..\\a.pdf"), canonicalDocKey("c:/a.pdf"));
    assert.equal(canonicalDocKey("/../../a.pdf"), canonicalDocKey("/a.pdf"));
    assert.equal(
      canonicalDocKey("\\\\Server\\Share\\..\\..\\a.pdf"),
      canonicalDocKey("//server/share/a.pdf")
    );
    assert.equal(
      canonicalDocKey("\\\\Server\\Share\\\\unter\\\\..\\a.pdf"),
      canonicalDocKey("//server/share/a.pdf")
    );
    assert.notEqual(canonicalDocKey("///var/docs/a.pdf"), canonicalDocKey("//var/docs/a.pdf"));
  });

  test("setRead matches slash/backslash aliases in targeted topic and updates all matching topics when topicName is null", () => {
    const lib = parseLibrary({
      schema_version: SCHEMA,
      topics: [
        { name: "A", documents: [{ path: "C:/Docs/Shared.pdf", filename: "Shared.pdf", read: false }] },
        { name: "B", documents: [{ path: "C:/Docs/Shared.pdf", filename: "Shared.pdf", read: false }] }
      ]
    });

    assert.equal(setRead(lib, "c:\\docs\\Shared.pdf", true, "B"), true);
    assert.deepEqual(lib.topics.map(t => t.documents[0].read), [false, true]);

    // Legacy call without topicName updates all topics referencing the document
    assert.equal(setRead(lib, "C:/Docs/Shared.pdf", false), true);
    assert.deepEqual(lib.topics.map(t => t.documents[0].read), [false, false]);
    assert.equal(setRead(lib, "C:/Docs/Shared.pdf", true), true);
    assert.deepEqual(lib.topics.map(t => t.documents[0].read), [true, true]);
  });

  test("parseLibrary rejects malformed topics/documents and non-boolean string 'false' safely", () => {
    for (const invalid of [
      { schema_version: SCHEMA, topics: "not-an-array" },
      { schema_version: SCHEMA, topics: [null] },
      { schema_version: SCHEMA, topics: [{ name: "", documents: [] }] },
      { schema_version: SCHEMA, topics: [{ name: "A", documents: "not-an-array" }] },
      { schema_version: SCHEMA, topics: [{ name: "A", documents: [null] }] },
      { schema_version: SCHEMA, topics: [{ name: "A", documents: [{ path: "", read: false }] }] }
    ]) {
      assert.throws(() => parseLibrary(invalid), /Ungültig/);
    }

    // String "false" must NOT silently coerce to true via Boolean("false")
    const parsed = parseLibrary({
      schema_version: SCHEMA,
      topics: [
        {
          name: "A",
          documents: [{ path: "C:/a.pdf", filename: "a.pdf", read: false, missing: false }]
        }
      ]
    });
    assert.equal(parsed.topics[0].documents[0].read, false);

    assert.throws(
      () =>
        parseLibrary({
          schema_version: SCHEMA,
          topics: [{ name: "A", documents: [{ path: "C:/a.pdf", read: "false" }] }]
        }),
      /Ungültig/
    );

    // Self-healing in loadLibrarySnapshot clears malformed persisted topics
    const store = new Map([
      [STORAGE_KEYS.library, JSON.stringify({ schema_version: SCHEMA, topics: "kaputt" })]
    ]);
    const storage = {
      getItem: k => store.get(k) ?? null,
      setItem: (k, v) => store.set(k, String(v)),
      removeItem: k => store.delete(k)
    };
    assert.deepEqual(loadLibrarySnapshot(storage), {
      library: null,
      activeTopic: null,
      error: "corrupt"
    });
    assert.equal(store.size, 0);
  });
});
