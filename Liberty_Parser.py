#Be sure to pip install liberty-parser matplotlib scipy numpy

from liberty.parser import parse_liberty
import os

# Ask the user for the file name
file_name = input("Enter the Liberty file name (e.g. my_file.lib): ")

# Build the path to the lib_files folder
file_path = os.path.join("Lib_Files", file_name)

# Check if the file exists before trying to open it
if not os.path.exists(file_path):
    print(f"Error: Could not find '{file_name}' in the lib_files folder.")
else:
    with open(file_path, "r") as f:
        lib = parse_liberty(f.read())

    print("Library name:", lib.args[0])

    for cell in lib.get_groups("cell"):
        print("Cell:", cell.args[0])