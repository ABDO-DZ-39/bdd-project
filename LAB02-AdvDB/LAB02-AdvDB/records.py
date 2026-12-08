import json
import struct
from pathlib import Path
from storage import insert_record, read_records


def load_schema(schema_file="schema.json"):
    with open(schema_file, "r", encoding="utf-8") as file:
        return json.load(file)


def get_table(schema, table_name):
    for table in schema["tables"]:
        if table["table_name"].lower() == table_name.lower():
            return table
    raise ValueError(f"Unknown table: {table_name}")


def get_field_size(field_type):
    if field_type == "int":
        return 4
    if field_type == "float":
        return 4
    if field_type.startswith("char(") and field_type.endswith(")"):
        return int(field_type[5:-1])
    if field_type.startswith("varchar(") and field_type.endswith(")"):
        return 1 + int(field_type[8:-1])
    raise ValueError(f"Unsupported field type: {field_type}")


def get_record_size(table):
    return sum(get_field_size(field["type"]) for field in table["fields"])


def encode_record(record_dict, table_name, schema):
    table = get_table(schema, table_name)
    encoded = bytearray()

    for field in table["fields"]:
        name = field["name"]
        field_type = field["type"]

        if name not in record_dict:
            raise ValueError(f"Missing field: {name}")

        value = record_dict[name]

        if field_type == "int":
            encoded.extend(struct.pack("<i", int(value)))
        elif field_type == "float":
            encoded.extend(struct.pack("<f", float(value)))
        elif field_type.startswith("char("):
            size = int(field_type[5:-1])
            raw = str(value).encode("utf-8")
            if len(raw) > size:
                raise ValueError(f"{name} exceeds {size} bytes")
            encoded.extend(raw.ljust(size, b" "))
        elif field_type.startswith("varchar("):
            size = int(field_type[8:-1])
            raw = str(value).encode("utf-8")
            if len(raw) > size or len(raw) > 255:
                raise ValueError(f"{name} exceeds the allowed length")
            encoded.append(len(raw))
            encoded.extend(raw.ljust(size, b" "))

    return bytes(encoded)


def decode_record(record_bytes, table_name, schema):
    table = get_table(schema, table_name)
    expected_size = get_record_size(table)

    if len(record_bytes) != expected_size:
        raise ValueError("Invalid record size")

    result = {}
    offset = 0

    for field in table["fields"]:
        name = field["name"]
        field_type = field["type"]

        if field_type == "int":
            result[name] = struct.unpack_from("<i", record_bytes, offset)[0]
            offset += 4
        elif field_type == "float":
            result[name] = struct.unpack_from("<f", record_bytes, offset)[0]
            offset += 4
        elif field_type.startswith("char("):
            size = int(field_type[5:-1])
            result[name] = record_bytes[offset:offset + size].decode("utf-8").rstrip()
            offset += size
        elif field_type.startswith("varchar("):
            size = int(field_type[8:-1])
            length = record_bytes[offset]
            offset += 1
            result[name] = record_bytes[offset:offset + length].decode("utf-8")
            offset += size

    return result


def insert_structured_record(table_name, schema, record_dict):
    table = get_table(schema, table_name)
    record_bytes = encode_record(record_dict, table_name, schema)
    insert_record(table["file_name"], record_bytes)


def read_all_structured_records(table_name, schema):
    table = get_table(schema, table_name)
    record_size = get_record_size(table)
    raw_records = read_records(table["file_name"], record_size)
    return [
        decode_record(record, table_name, schema)
        for record in raw_records
    ]
