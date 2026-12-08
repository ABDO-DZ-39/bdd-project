import re
from records import (
    get_table,
    insert_structured_record,
    read_all_structured_records
)


def parse_value(value):
    value = value.strip().rstrip(";").strip()

    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]

    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def split_csv_values(text):
    parts = []
    current = []
    quote = None

    for char in text:
        if char in ("'", '"'):
            if quote is None:
                quote = char
            elif quote == char:
                quote = None
            current.append(char)
        elif char == "," and quote is None:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)

    parts.append("".join(current).strip())
    return parts


def parse_select_query(query, schema):
    pattern = re.fullmatch(
        r"\s*SELECT\s+(.+?)\s+FROM\s+([A-Za-z_]\w*)"
        r"(?:\s+WHERE\s+([A-Za-z_]\w*)\s*(>=|<=|!=|=|>|<)\s*(.+?))?\s*;?\s*",
        query,
        re.IGNORECASE
    )

    if not pattern:
        raise ValueError("Invalid SELECT query")

    fields_text, table_name, condition_field, operator, condition_value = pattern.groups()
    table = get_table(schema, table_name)
    available_fields = [field["name"] for field in table["fields"]]

    fields = ["*"] if fields_text.strip() == "*" else [
        item.strip() for item in fields_text.split(",")
    ]

    for field in fields:
        if field != "*" and field.lower() not in [name.lower() for name in available_fields]:
            raise ValueError(f"Unknown field: {field}")

    condition = None
    if condition_field:
        if condition_field.lower() not in [name.lower() for name in available_fields]:
            raise ValueError(f"Unknown field: {condition_field}")
        condition = {
            "field": condition_field,
            "operator": operator,
            "value": parse_value(condition_value)
        }

    return {
        "fields": fields,
        "table": table_name,
        "condition": condition
    }


def parse_insert_query(query, schema):
    pattern = re.fullmatch(
        r"\s*INSERT\s+INTO\s+([A-Za-z_]\w*)\s*"
        r"\((.*?)\)\s*VALUES\s*\((.*)\)\s*;?\s*",
        query,
        re.IGNORECASE
    )

    if not pattern:
        raise ValueError("Invalid INSERT query")

    table_name, fields_text, values_text = pattern.groups()
    table = get_table(schema, table_name)
    fields = [item.strip() for item in split_csv_values(fields_text)]
    values = [parse_value(item) for item in split_csv_values(values_text)]
    available_fields = [field["name"] for field in table["fields"]]

    if len(fields) != len(values):
        raise ValueError("Fields count must match values count")

    if len(set(name.lower() for name in fields)) != len(fields):
        raise ValueError("Duplicate fields are not allowed")

    for field in fields:
        if field.lower() not in [name.lower() for name in available_fields]:
            raise ValueError(f"Unknown field: {field}")

    record = {}
    for schema_field in table["fields"]:
        matching = next(
            (index for index, name in enumerate(fields)
             if name.lower() == schema_field["name"].lower()),
            None
        )
        if matching is None:
            raise ValueError(f"Missing field: {schema_field['name']}")
        record[schema_field["name"]] = values[matching]

    return {
        "table": table_name,
        "fields": fields,
        "values": values,
        "record": record
    }


def compare_values(left, operator, right):
    if operator == "=":
        return str(left).lower() == str(right).lower() if isinstance(left, str) or isinstance(right, str) else left == right
    if operator == "!=":
        return left != right
    if operator == ">":
        return left > right
    if operator == "<":
        return left < right
    if operator == ">=":
        return left >= right
    if operator == "<=":
        return left <= right
    raise ValueError(f"Unsupported operator: {operator}")


def execute_query(query, schema):
    if re.match(r"\s*SELECT\b", query, re.IGNORECASE):
        parsed = parse_select_query(query, schema)
        rows = read_all_structured_records(parsed["table"], schema)
        condition = parsed["condition"]

        if condition:
            rows = [
                row for row in rows
                if compare_values(
                    row[condition["field"]],
                    condition["operator"],
                    condition["value"]
                )
            ]

        if parsed["fields"] != ["*"]:
            selected = parsed["fields"]
            rows = [
                {
                    key: next(value for name, value in row.items()
                              if name.lower() == key.lower())
                    for key in selected
                }
                for row in rows
            ]

        return rows

    if re.match(r"\s*INSERT\b", query, re.IGNORECASE):
        parsed = parse_insert_query(query, schema)
        insert_structured_record(parsed["table"], schema, parsed["record"])
        return "Record inserted successfully"

    raise ValueError("Only SELECT and INSERT queries are supported")
