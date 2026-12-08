from pathlib import Path
from heap_file import (
    PAGE_SIZE,
    create_heap_file,
    insert_record_to_file,
    get_record_from_file,
    get_all_record_from_file,
    calculate_free_space,
    read_page
)


def display_records(records):
    if not records:
        print("No records found")
        return
    for index, record in enumerate(records):
        print(f"Record {index}: {record!r}")


def main():
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    file_name = data_dir / "students.heap"
    if not file_name.exists():
        create_heap_file(file_name)

    print("Simple Heap File System")
    print("1. Insert a record")
    print("2. Retrieve a record")
    print("3. Display all records")
    print("4. Display page free space")
    print("5. Exit")

    while True:
        choice = input("\nChoose an option: ").strip()
        try:
            if choice == "1":
                value = input("Enter record text: ")
                page_number = insert_record_to_file(file_name, value.encode("utf-8"))
                print(f"Record inserted into page {page_number}")
            elif choice == "2":
                page_number = int(input("Page number: "))
                record_id = int(input("Record ID (starting from 0): "))
                record = get_record_from_file(file_name, page_number, record_id)
                print("Record:", record.decode("utf-8", errors="replace"))
            elif choice == "3":
                display_records(get_all_record_from_file(file_name))
            elif choice == "4":
                page_count = file_name.stat().st_size // PAGE_SIZE
                if page_count == 0:
                    print("The heap file has no pages")
                for page_number in range(page_count):
                    page = read_page(file_name, page_number)
                    print(f"Page {page_number}: {calculate_free_space(page)} bytes free")
            elif choice == "5":
                print("Program closed")
                break
            else:
                print("Invalid option")
        except (ValueError, IndexError, OSError) as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
