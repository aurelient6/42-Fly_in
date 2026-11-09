def load_data(file_name: str):
    with open(file_name, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            print(line, end="")


if __name__ == "__main__":
    load_data("mapexample.txt")
