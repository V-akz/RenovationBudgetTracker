def main():
    # Keep every expense in this list while the program is running.
    expenses = []

    # Show the menu until the user chooses to exit.
    while True:
        print("\nRenovation Budget Tracker")
        print("1. Add Expense")
        print("2. Show Expenses")
        print("3. Show Total Cost")
        print("4. Exit")

        choice = input("Choose an option: ").strip()

        # Ask for the expense details and save them in the list.
        if choice == "1":
            name = input("Enter the expense name: ").strip()

            # Keep asking until the amount is entered as a number.
            while True:
                try:
                    amount = float(input("Enter the expense amount: "))
                    break
                except ValueError:
                    print("Please enter a valid number.")

            expenses.append({"name": name, "amount": amount})
            print("Expense added.")

        # Show every saved expense, or a friendly message if the list is empty.
        elif choice == "2":
            if not expenses:
                print("No expenses have been recorded yet.")
            else:
                print("\nRecorded Expenses:")
                for expense in expenses:
                    print(f"{expense['name']} - Amount: {expense['amount']:.2f}")

        # Add each saved amount together to show the total renovation cost.
        elif choice == "3":
            if not expenses:
                print("No expenses have been recorded yet.")
            else:
                total_cost = 0
                for expense in expenses:
                    total_cost += expense["amount"]
                print(f"Total renovation cost: {total_cost:.2f}")

        # Leave the menu and finish the program.
        elif choice == "4":
            print("Goodbye!")
            break

        # Let the user know when they choose an option not on the menu.
        else:
            print("Invalid option. Please choose 1, 2, 3, or 4.")


# Start the application when this file is run directly.
if __name__ == "__main__":
    main()