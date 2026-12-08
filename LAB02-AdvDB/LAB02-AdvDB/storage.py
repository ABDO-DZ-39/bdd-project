from pathlib import Path


def insert_record(file_name, record_bytes):
    path = Path(file_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as file:
        file.write(record_bytes)


def read_records(file_name, record_size):
    path = Path(file_name)
    if not path.exists():
        return []
    data = path.read_bytes()
    if len(data) % record_size != 0:
        raise ValueError(f"Invalid heap file size: {file_name}")
    return [
        data[index:index + record_size]
        for index in range(0, len(data), record_size)
    ]
