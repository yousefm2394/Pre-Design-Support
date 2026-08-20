import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from spd.rag_pipeline import chunk_text, source_chunks


class RagPipelineTests(unittest.TestCase):
    def test_chunk_size_and_overlap(self):
        text = "0123456789" * 250
        chunks = chunk_text(text, chunk_size=1000, overlap=200)
        self.assertEqual(len(chunks), 4)
        self.assertEqual(len(chunks[0]), 1000)
        self.assertEqual(chunks[0][-200:], chunks[1][:200])
        self.assertEqual(chunks[1][-200:], chunks[2][:200])
        overlap = min(200, len(chunks[2]), len(chunks[3]))
        self.assertEqual(chunks[2][-overlap:], chunks[3][:overlap])

    def test_invalid_overlap(self):
        with self.assertRaises(ValueError):
            chunk_text("abc", chunk_size=10, overlap=10)

    def test_source_metadata(self):
        path = Path("/tmp/rag-test-source.md")
        path.write_text("A" * 1200, encoding="utf-8")
        records = list(source_chunks(path, 1000, 200))
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0][1]["chunk_index"], 0)
        self.assertEqual(records[1][1]["chunk_index"], 1)
        path.unlink()


if __name__ == "__main__":
    unittest.main()
