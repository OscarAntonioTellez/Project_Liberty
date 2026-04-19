#Be sure to pip install liberty-parser matplotlib scipy numpy

from liberty.parser import parse_liberty
import os

# Ask the user for the file name
file_name = input("Enter the Liberty file name (e.g. my_file.lib): ")

# Build the path to the lib_files folder
file_path = os.path.join("lib_files", file_name)

# Check if the file exists before trying to open it
if not os.path.exists(file_path):
    print(f"Error: Could not find '{file_name}' in the lib_files folder.")
else:
    with open(file_path, "r") as f:
        lib = parse_liberty(f.read())

    # Get all cells and display them
    cells = lib.get_groups("cell")
    print("\nAvailable cells:")
    for i, cell in enumerate(cells):
        print(f"  {i + 1}. {cell.args[0]}")

    # Ask the user to pick a cell
    choice = int(input("\nEnter the number of the cell you want to visualize: ")) - 1
    selected_cell = cells[choice]
    print(f"\nYou selected: {selected_cell.args[0]}")

    # Get all output pins for the selected cell
    pins = [pin for pin in selected_cell.get_groups("pin") 
            if pin.get_attribute("direction") and 
            pin.get_attribute("direction") == "output"]

    if len(pins) == 0:
        print("Error: No output pins found for this cell.")
    elif len(pins) == 1:
        # Only one output pin, select it automatically
        selected_pin = pins[0]
        print(f"\nOutput pin: {selected_pin.args[0]} (auto-selected, only one available)")
    else:
        # Multiple output pins, let the user choose
        print("\nAvailable output pins:")
        for i, pin in enumerate(pins):
            print(f"  {i + 1}. {pin.args[0]}")
        
        choice = int(input("\nEnter the number of the pin you want: ")) - 1
        selected_pin = pins[choice]
        print(f"\nYou selected pin: {selected_pin.args[0]}")