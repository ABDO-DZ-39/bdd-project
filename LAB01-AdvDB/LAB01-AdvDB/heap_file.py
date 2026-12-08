import os
import struct

PAGE_SIZE = 4096
FOOTER_SIZE = 4
SLOT_SIZE = 4


def create_heap_file(file_name):
    with open(file_name, "wb"):
        pass


def read_page(file_name, page_number):
    if page_number < 0:
        raise ValueError("Page number cannot be negative")
    file_size = os.path.getsize(file_name)
    if file_size % PAGE_SIZE:
        raise ValueError("Heap file contains an incomplete page")
    if page_number >= file_size // PAGE_SIZE:
        raise ValueError(f"Page {page_number} does not exist")
    with open(file_name, "rb") as file:
        file.seek(page_number * PAGE_SIZE)
        return file.read(PAGE_SIZE)


def write_page(file_name, page_number, page_data):
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Page data must be exactly {PAGE_SIZE} bytes")
    file_size = os.path.getsize(file_name)
    if file_size % PAGE_SIZE:
        raise ValueError("Heap file contains an incomplete page")
    if page_number < 0 or page_number >= file_size // PAGE_SIZE:
        raise ValueError(f"Page {page_number} does not exist")
    with open(file_name, "r+b") as file:
        file.seek(page_number * PAGE_SIZE)
        file.write(page_data)


def append_page(file_name, page_data):
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Page data must be exactly {PAGE_SIZE} bytes")
    with open(file_name, "ab") as file:
        file.write(page_data)


def get_page_metadata(page_data):
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Page data must be exactly {PAGE_SIZE} bytes")
    slot_count = struct.unpack_from(">H", page_data, PAGE_SIZE - 4)[0]
    free_offset = struct.unpack_from(">H", page_data, PAGE_SIZE - 2)[0]
    if free_offset > PAGE_SIZE - FOOTER_SIZE:
        raise ValueError("Invalid free space offset")
    slot_start = PAGE_SIZE - FOOTER_SIZE - slot_count * SLOT_SIZE
    if slot_start < 0 or free_offset > slot_start:
        raise ValueError("Invalid page metadata")
    return free_offset, slot_count


def calculate_free_space(page_data):
    free_offset, slot_count = get_page_metadata(page_data)
    slot_start = PAGE_SIZE - FOOTER_SIZE - slot_count * SLOT_SIZE
    return slot_start - free_offset


def insert_record_data_to_page_data(page_data, record_data):
    if not isinstance(record_data, bytes):
        raise TypeError("record_data must be bytes")
    if not record_data:
        raise ValueError("Empty records are not allowed")
    free_offset, slot_count = get_page_metadata(page_data)
    if len(record_data) + SLOT_SIZE > calculate_free_space(page_data):
        raise ValueError("Not enough free space in page")
    page = bytearray(page_data)
    page[free_offset:free_offset + len(record_data)] = record_data
    slot_position = PAGE_SIZE - FOOTER_SIZE - (slot_count + 1) * SLOT_SIZE
    struct.pack_into(">HH", page, slot_position, free_offset, len(record_data))
    struct.pack_into(">H", page, PAGE_SIZE - 4, slot_count + 1)
    struct.pack_into(">H", page, PAGE_SIZE - 2, free_offset + len(record_data))
    return bytes(page)


def insert_record_to_file(file_name, record_data):
    if not os.path.exists(file_name):
        create_heap_file(file_name)
    file_size = os.path.getsize(file_name)
    if file_size % PAGE_SIZE:
        raise ValueError("Heap file contains an incomplete page")
    page_count = file_size // PAGE_SIZE
    for page_number in range(page_count):
        page = read_page(file_name, page_number)
        try:
            updated = insert_record_data_to_page_data(page, record_data)
            write_page(file_name, page_number, updated)
            return page_number
        except ValueError as error:
            if str(error) != "Not enough free space in page":
                raise
    new_page = insert_record_data_to_page_data(b"\x00" * PAGE_SIZE, record_data)
    append_page(file_name, new_page)
    return page_count


def get_record_from_page(page_data, record_id):
    free_offset, slot_count = get_page_metadata(page_data)
    if record_id < 0 or record_id >= slot_count:
        raise IndexError(f"Record ID {record_id} does not exist")
    slot_position = PAGE_SIZE - FOOTER_SIZE - (record_id + 1) * SLOT_SIZE
    offset, length = struct.unpack_from(">HH", page_data, slot_position)
    if offset + length > free_offset:
        raise ValueError("Invalid record slot")
    return page_data[offset:offset + length]


def get_record_from_file(file_name, page_number, record_id):
    return get_record_from_page(read_page(file_name, page_number), record_id)


def get_all_record_from_page(page_data):
    _, slot_count = get_page_metadata(page_data)
    return [get_record_from_page(page_data, record_id) for record_id in range(slot_count)]


def get_all_record_from_file(file_name):
    if not os.path.exists(file_name):
        return []
    file_size = os.path.getsize(file_name)
    if file_size % PAGE_SIZE:
        raise ValueError("Heap file contains an incomplete page")
    return [
        record
        for page_number in range(file_size // PAGE_SIZE)
        for record in get_all_record_from_page(read_page(file_name, page_number))
    ]
