#Be sure to pip install liberty-parser matplotlib scipy numpy

from liberty.parser import parse_liberty
import matplotlib.pyplot as plt
import numpy as np
import os

while True:
    def get_user_choice(prompt, min_val, max_val):
        while True:
            try:
                choice = int(input(prompt))
                if min_val <= choice <= max_val:
                    return choice
                else:
                    print(f"Please enter a number between {min_val} and {max_val}.")
            except ValueError:
                print("Invalid input. Please enter a number.")

# --- File Loading ---
    while True:
        file_name = input("Enter the Liberty file name (e.g. my_file.lib): ")
        file_path = os.path.join("lib_files", file_name)
        if os.path.exists(file_path):
            with open(file_path, "r") as f:
                lib = parse_liberty(f.read())
            cells = lib.get_groups("cell")
            break
        else:
            print(f"Error: Could not find '{file_name}' in the lib_files folder. Please try again.")

# --- Cell and Pin Selection ---
    while True:
        print("\nAvailable cells:")
        for i, cell in enumerate(cells):
            print(f"  {i + 1}. {cell.args[0]}")

        choice = get_user_choice("\nEnter the number of the cell you want to visualize: ", 1, len(cells)) - 1
        selected_cell = cells[choice]
        print(f"\nYou selected: {selected_cell.args[0]}")

        pins = [pin for pin in selected_cell.get_groups("pin")
                if pin.get_attribute("direction") == "output"]

        if len(pins) == 0:
            print("Error: No output pins found for this cell. Please select a different cell.")
            continue
        elif len(pins) == 1:
            selected_pin = pins[0]
            print(f"\nOutput pin: {selected_pin.args[0]} (auto-selected, only one available)")
            break
        else:
            print("\nAvailable output pins:")
            for i, pin in enumerate(pins):
                print(f"  {i + 1}. {pin.args[0]}")
            choice = get_user_choice("\nEnter the number of the pin you want: ", 1, len(pins)) - 1
            selected_pin = pins[choice]
            print(f"\nYou selected pin: {selected_pin.args[0]}")
            break

# --- Timing Table Selection ---
    timing_groups = selected_pin.get_groups("timing")

    table_options = []
    for timing in timing_groups:
        for table_name in ["cell_rise", "cell_fall", "rise_transition", "fall_transition"]:
            table = timing.get_group(table_name)
            if table is not None:
                table_options.append((table_name, timing, table))

    if len(table_options) == 0:
        print("Error: No timing tables found for this pin.")
    else:
        print("\nAvailable timing tables:")
        for i, (table_name, timing, table) in enumerate(table_options):
            related_pin = timing.get_attribute("related_pin")
            timing_sense = timing.get_attribute("timing_sense")
            print(f"  {i + 1}. {table_name} (related pin: {related_pin}, timing sense: {timing_sense})")

        choice = get_user_choice("\nEnter the number of the table you want to visualize: ", 1, len(table_options)) - 1
        selected_table_name, selected_timing, selected_table = table_options[choice]

        related_pin = selected_timing.get_attribute("related_pin")
        timing_sense = selected_timing.get_attribute("timing_sense")
        print(f"\nYou selected: {selected_table_name} (related pin: {related_pin}, timing sense: {timing_sense})")

    # --- Extract Data ---
        index_1 = [float(x) for x in selected_table.get_array("index_1")[0]]
        index_2 = [float(x) for x in selected_table.get_array("index_2")[0]]

        values_raw = selected_table.get_array("values")
        values = np.array([[float(x) for x in row] for row in values_raw])

        print("\nIndex 1 (input slew):", index_1)
        print("Index 2 (output capacitance):", index_2)
        print("Values matrix:")
        print(values)

    # --- Interpolation Functions ---
        def lagrange_interpolate(x_points, y_points, x):
            """Evaluate Lagrange interpolating polynomial at x."""
            n = len(x_points)
            result = 0.0
            for i in range(n):
                term = y_points[i]
                for j in range(n):
                    if i != j:
                        term *= (x - x_points[j]) / (x_points[i] - x_points[j])
                result += term
            return result

        def cubic_spline_coefficients(x, y):
            """Compute natural cubic spline coefficients for given points."""
            n = len(x)
            h = [x[i+1] - x[i] for i in range(n-1)]

            A = np.zeros((n, n))
            b = np.zeros(n)

            A[0][0] = 1
            A[n-1][n-1] = 1

            for i in range(1, n-1):
                A[i][i-1] = h[i-1]
                A[i][i]   = 2 * (h[i-1] + h[i])
                A[i][i+1] = h[i]
                b[i] = 3 * ((y[i+1] - y[i]) / h[i] - (y[i] - y[i-1]) / h[i-1])

            c = np.linalg.solve(A, b)

            b_coef = np.zeros(n-1)
            d_coef = np.zeros(n-1)
            for i in range(n-1):
                d_coef[i] = (c[i+1] - c[i]) / (3 * h[i])
                b_coef[i] = (y[i+1] - y[i]) / h[i] - h[i] * (2*c[i] + c[i+1]) / 3

            return b_coef, c, d_coef

        def cubic_spline_evaluate(x_points, y_points, b, c, d, x):
            """Evaluate cubic spline at point x."""
            n = len(x_points)
            i = n - 2
            for k in range(n-1):
                if x <= x_points[k+1]:
                    i = k
                    break
            dx = x - x_points[i]
            return y_points[i] + b[i]*dx + c[i]*dx**2 + d[i]*dx**3

    # --- Build Dense Grid ---
        index_1_dense = np.linspace(min(index_1), max(index_1), len(index_1) * 10)
        index_2_dense = np.linspace(min(index_2), max(index_2), len(index_2) * 10)
        X, Y = np.meshgrid(index_2_dense, index_1_dense)

    # --- Lagrange Interpolation ---
        print("Running Lagrange interpolation...")
        Z_lagrange = np.zeros((len(index_1_dense), len(index_2_dense)))
        for i, s in enumerate(index_1_dense):
            for j, c in enumerate(index_2_dense):
                row_interp = [lagrange_interpolate(index_2, list(values[k, :]), c) for k in range(len(index_1))]
                Z_lagrange[i, j] = lagrange_interpolate(index_1, row_interp, s)

    # --- Cubic Spline Interpolation ---
        print("Running cubic spline interpolation...")
        Z_spline = np.zeros((len(index_1_dense), len(index_2_dense)))
        for j, c in enumerate(index_2_dense):
            col_values = [lagrange_interpolate(index_2, list(values[k, :]), c) for k in range(len(index_1))]
            b_coef, c_coef, d_coef = cubic_spline_coefficients(index_1, col_values)
            for i, s in enumerate(index_1_dense):
                Z_spline[i, j] = cubic_spline_evaluate(index_1, col_values, b_coef, c_coef, d_coef, s)

        print("Interpolation complete!")

    # --- Method Selection ---
        print("\nInterpolation methods:")
        print("  1. Spline")
        print("  2. Lagrange")
        method_choice = get_user_choice("\nSelect an interpolation method: ", 1, 2)

        if method_choice == 1:
            Z = Z_spline
            method_name = "Spline"
        else:
            Z = Z_lagrange
            method_name = "Lagrange"

    # --- Accuracy Report ---
            print("\n--- Accuracy Report ---")
            lagrange_pass = True
            spline_pass = True

            for i, s in enumerate(index_1):
                for j, c in enumerate(index_2):
                    actual = values[i, j]

                # Check Lagrange
                    lagrange_val = lagrange_interpolate(index_1, 
                        [lagrange_interpolate(index_2, list(values[k, :]), c) for k in range(len(index_1))], s)
                    lagrange_error = abs(lagrange_val - actual) / abs(actual) * 100 if actual != 0 else 0
                    if lagrange_error > 1.0:
                        print(f"  FAIL (Lagrange) at slew={s}, cap={c}: expected {actual:.4f}, got {lagrange_val:.4f}, error={lagrange_error:.2f}%")
                        lagrange_pass = False

                # Check Spline
                    col_vals = [lagrange_interpolate(index_2, list(values[k, :]), c) for k in range(len(index_1))]
                    b_coef, c_coef, d_coef = cubic_spline_coefficients(index_1, col_vals)
                    spline_val = cubic_spline_evaluate(index_1, col_vals, b_coef, c_coef, d_coef, s)
                    spline_error = abs(spline_val - actual) / abs(actual) * 100 if actual != 0 else 0
                    if spline_error > 1.0:
                        print(f"  FAIL (Spline) at slew={s}, cap={c}: expected {actual:.4f}, got {spline_val:.4f}, error={spline_error:.2f}%")
                        spline_pass = False

            print(f"  Lagrange: {'PASS' if lagrange_pass else 'FAIL'}")
            print(f"  Spline:   {'PASS' if spline_pass else 'FAIL'}")
            print("-----------------------")

    # --- Method Comparison ---
            print("\n--- Method Comparison ---")
        
            max_diff = 0.0
            avg_diff = 0.0
            count = 0

            for i in range(len(index_1_dense)):
                for j in range(len(index_2_dense)):
                    diff = abs(Z_lagrange[i, j] - Z_spline[i, j])
                    avg_diff += diff
                    count += 1
                    if diff > max_diff:
                        max_diff = diff

            avg_diff /= count

            print(f"  Max difference between methods:     {max_diff:.6f} ns")
            print(f"  Average difference between methods: {avg_diff:.6f} ns")

            if max_diff < 0.001:
                print("  Verdict: Both methods agree closely — either is reliable for this table.")
            elif max_diff < 0.01:
                print("  Verdict: Minor differences detected — spline is likely smoother.")
            else:
                print("  Verdict: Notable differences detected — review plot carefully.")
        
            print("-------------------------")

    # --- Plot ---
        fig = plt.figure(figsize=(16, 6))

    # --- Spline Plot ---
        ax1 = fig.add_subplot(121, projection='3d')
        ax1.plot_wireframe(X, Y, Z_spline, color='blue', linewidth=0.5)
        X_orig, Y_orig = np.meshgrid(index_2, index_1)
        ax1.scatter(X_orig, Y_orig, values, color='red', s=20, zorder=5, label='Original data points')
        ax1.set_xlabel("Output Capacitance")
        ax1.set_ylabel("Input Slew Rate")
        ax1.set_zlabel("Timing Value (ns)")
        ax1.set_title(f"{selected_cell.args[0]} | Pin: {selected_pin.args[0]}\n{selected_table_name} | Spline")
        ax1.legend()

    # --- Lagrange Plot ---
        ax2 = fig.add_subplot(122, projection='3d')
        ax2.plot_wireframe(X, Y, Z_lagrange, color='green', linewidth=0.5)
        ax2.scatter(X_orig, Y_orig, values, color='red', s=20, zorder=5, label='Original data points')
        ax2.set_xlabel("Output Capacitance")
        ax2.set_ylabel("Input Slew Rate")
        ax2.set_zlabel("Timing Value (ns)")
        ax2.set_title(f"{selected_cell.args[0]} | Pin: {selected_pin.args[0]}\n{selected_table_name} | Lagrange")
        ax2.legend()

        plt.suptitle(f"Interpolation Comparison — {selected_cell.args[0]} | {selected_table_name}", fontsize=13)
        plt.tight_layout()
        plt.show()

        # --- Restart Prompt ---
    print("\nWould you like to visualize another table?")
    print("  1. Yes")
    print("  2. No")
    restart_choice = get_user_choice("Enter your choice: ", 1, 2)
    if restart_choice == 2:
        print("Goodbye!")
        break