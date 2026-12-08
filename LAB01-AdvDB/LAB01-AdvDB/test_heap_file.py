import tempfile
import unittest
from pathlib import Path
from heap_file import (
    PAGE_SIZE, create_heap_file, read_page, write_page, append_page,
    calculate_free_space, insert_record_data_to_page_data,
    insert_record_to_file, get_record_from_page, get_record_from_file,
    get_all_record_from_page, get_all_record_from_file
)


class HeapFileTests(unittest.TestCase):
    def test_empty_page(self):
        self.assertEqual(calculate_free_space(b"\x00" * PAGE_SIZE), PAGE_SIZE - 4)

    def test_page_records(self):
        page = b"\x00" * PAGE_SIZE
        page = insert_record_data_to_page_data(page, b"Hello")
        page = insert_record_data_to_page_data(page, b"Database")
        self.assertEqual(get_record_from_page(page, 0), b"Hello")
        self.assertEqual(get_record_from_page(page, 1), b"Database")
        self.assertEqual(get_all_record_from_page(page), [b"Hello", b"Database"])

    def test_file_functions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.heap"
            create_heap_file(path)
            append_page(path, b"\x00" * PAGE_SIZE)
            updated = insert_record_data_to_page_data(read_page(path, 0), b"First")
            write_page(path, 0, updated)
            self.assertEqual(read_page(path, 0), updated)

    def test_heap_file_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.heap"
            insert_record_to_file(path, b"Alpha")
            insert_record_to_file(path, b"Beta")
            self.assertEqual(get_record_from_file(path, 0, 1), b"Beta")
            self.assertEqual(get_all_record_from_file(path), [b"Alpha", b"Beta"])

    def test_new_page_when_full(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.heap"
            record = b"Z" * 3000
            insert_record_to_file(path, record)
            insert_record_to_file(path, record)
            self.assertEqual(get_all_record_from_file(path), [record, record])


if __name__ == "__main__":
    unittest.main()
