
import json
from datetime import date


# Load existing expenses
def load_expenses():
    try:
        with open("expenses.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        return []


# Save expenses
def save_expenses():
    with open("expenses.json", "w") as file:
        json.dump(expenses, file, indent=4)


# Add expense
def add_expense():
    try:
        amount = float(input("Enter expense amount: "))

        if amount <= 0:
            print("Amount must be greater than zero!")
            return

        category = input("Enter category: ").strip()
        description = input("Enter description: ").strip()

        expense = {
            "amount": amount,
            "category": category,
            "description": description,
            "date": str(date.today())
        }

        expenses.append(expense)
        save_expenses()

        print("Expense added successfully!")

    except ValueError:
        print("Please enter a valid amount!")


# View all expenses
def view_expenses():
    if not expenses:
        print("No expenses found!")
        return

    print("\n===== ALL EXPENSES =====")

    for index, expense in enumerate(expenses, start=1):
        print(f"\nExpense {index}")
        print(f"Amount: ₹{expense['amount']:.2f}")
        print("Category:", expense["category"])
        print("Description:", expense["description"])
        print("Date:", expense.get("date", "Date unavailable"))


# Calculate total expenses
def total_expenses():
    total = sum(expense["amount"] for expense in expenses)
    print(f"Total spending: ₹{total:.2f}")


# Category-wise summary
def category_summary():
    if not expenses:
        print("No expenses found!")
        return

    summary = {}

    for expense in expenses:
        category = expense["category"]
        summary[category] = (
            summary.get(category, 0) + expense["amount"]
        )

    print("\n===== CATEGORY SUMMARY =====")

    for category, amount in summary.items():
        print(f"{category}: ₹{amount:.2f}")


# Date-wise expenses
def date_summary():
    if not expenses:
        print("No expenses found!")
        return

    search_date = input("Enter date (YYYY-MM-DD): ")

    found = False
    total = 0

    print(f"\n===== EXPENSES ON {search_date} =====")

    for expense in expenses:
        if expense.get("date") == search_date:
            print(
                f"{expense['category']} - "
                f"₹{expense['amount']:.2f} - "
                f"{expense['description']}"
            )
            total += expense["amount"]
            found = True

    if found:
        print(f"Total for this date: ₹{total:.2f}")
    else:
        print("No expenses found for this date.")


# Edit expense
def edit_expense():
    if not expenses:
        print("No expenses available to edit!")
        return

    view_expenses()

    try:
        number = int(input("\nEnter expense number to edit: "))

        if number < 1 or number > len(expenses):
            print("Invalid expense number!")
            return

        expense = expenses[number - 1]

        print("\nLeave a field blank to keep its current value.")

        new_amount = input(
            f"Enter new amount ({expense['amount']}): "
        ).strip()

        new_category = input(
            f"Enter new category ({expense['category']}): "
        ).strip()

        new_description = input(
            f"Enter new description ({expense['description']}): "
        ).strip()

        if new_amount:
            amount = float(new_amount)

            if amount <= 0:
                print("Amount must be greater than zero!")
                return

            expense["amount"] = amount

        if new_category:
            expense["category"] = new_category

        if new_description:
            expense["description"] = new_description

        save_expenses()
        print("Expense updated successfully!")

    except ValueError:
        print("Please enter a valid number or amount!")


# Delete expense
def delete_expense():
    if not expenses:
        print("No expenses available to delete!")
        return

    view_expenses()

    try:
        number = int(input("\nEnter expense number to delete: "))

        if number < 1 or number > len(expenses):
            print("Invalid expense number!")
            return

        deleted_expense = expenses.pop(number - 1)
        save_expenses()

        print(
            f"Deleted {deleted_expense['category']} expense "
            f"of ₹{deleted_expense['amount']:.2f}."
        )

    except ValueError:
        print("Please enter a valid expense number!")


# Search expenses
def search_expenses():
    if not expenses:
        print("No expenses found!")
        return

    print("\n===== SEARCH EXPENSES =====")
    print("1. Search by Category")
    print("2. Search by Description")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        search = input("Enter category to search: ").strip().lower()
        key = "category"

    elif choice == "2":
        search = input("Enter description to search: ").strip().lower()
        key = "description"

    else:
        print("Invalid choice!")
        return

    if not search:
        print("Search cannot be empty!")
        return

    found = False

    print("\n===== SEARCH RESULTS =====")

    for index, expense in enumerate(expenses, start=1):
        value = expense.get(key, "").lower()

        if search in value:
            print(f"\nExpense {index}")
            print(f"Amount: ₹{expense['amount']:.2f}")
            print("Category:", expense["category"])
            print("Description:", expense["description"])
            print("Date:", expense.get("date", "Date unavailable"))
            found = True

    if not found:
        print("No matching expenses found!")


# Main application
expenses = load_expenses()

while True:
    print("\n===== EXPENSE TRACKER =====")
    print("1. Add Expense")
    print("2. View Expenses")
    print("3. Total Spending")
    print("4. Category Summary")
    print("5. Date-wise Expenses")
    print("6. Edit Expense")
    print("7. Delete Expense")
    print("8. Search Expenses")
    print("9. Exit")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        add_expense()

    elif choice == "2":
        view_expenses()

    elif choice == "3":
        total_expenses()

    elif choice == "4":
        category_summary()

    elif choice == "5":
        date_summary()

    elif choice == "6":
        edit_expense()

    elif choice == "7":
        delete_expense()

    elif choice == "8":
        search_expenses()

    elif choice == "9":
        print("Thank you for using Expense Tracker!")
        break

    else:
        print("Invalid choice! Please try again.")
