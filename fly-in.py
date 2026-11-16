from parsing import Parser
from parsing_error import ParsingError
from file_error import FileError
import sys


if __name__ == "__main__":
    try:
        print(Parser("mapexample.txt").load_data())
    except (ParsingError, FileError) as e:
        print(f"Error: {e}")
        sys.exit(1)
