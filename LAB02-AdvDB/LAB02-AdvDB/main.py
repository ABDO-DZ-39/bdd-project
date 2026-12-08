from records import load_schema, read_all_structured_records
from query_processor import execute_query


def display_result(result):
    if isinstance(result, str):
        print(result)
        return

    if not result:
        print("No records found")
        return

    columns = list(result[0].keys())
    widths = {
        column: max(
            len(column),
            max(len(str(row[column])) for row in result)
        )
        for column in columns
    }

    header = " | ".join(column.ljust(widths[column]) for column in columns)
    separator = "-+-".join("-" * widths[column] for column in columns)

    print(header)
    print(separator)

    for row in result:
        print(" | ".join(str(row[column]).ljust(widths[column]) for column in columns))


def main():
    schema = load_schema()

    print("Binary Record Management and Query Processor")
    print("Available tables: Employee, Dept")
    print("Examples:")
    print("SELECT * FROM Employee;")
    print("SELECT name, salary FROM Employee WHERE id = 3;")
    print("INSERT INTO Employee (id, name, salary) VALUES (4, 'Alice', 4500);")
    print("Type exit to close the program")

    while True:
        query = input("\nSQL> ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        try:
            result = execute_query(query, schema)
            display_result(result)
        except (ValueError, TypeError, KeyError) as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
