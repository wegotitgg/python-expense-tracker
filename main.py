
import json
from datetime import date, datetime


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


# Total expenses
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

    try:
        datetime.strptime(search_date, "%Y-%m-%d")
    except ValueError:
        print("Invalid date format!")
        return

    matching = [
        expense for expense in expenses
        if expense.get("date") == search_date
    ]

    if not matching:
        print("No expenses found for this date!")
        return

    print(f"\n===== EXPENSES ON {search_date} =====")

    for expense in matching:
        print(
            f"{expense['category']} - "
            f"₹{expense['amount']:.2f} - "
            f"{expense['description']}"
        )

    print(
        f"Total: ₹{sum(e['amount'] for e in matching):.2f}"
    )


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

        print("Leave a field blank to keep its current value.")

        new_amount = input(
            f"New amount ({expense['amount']}): "
        ).strip()

        new_category = input(
            f"New category ({expense['category']}): "
        ).strip()

        new_description = input(
            f"New description ({expense['description']}): "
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

        deleted = expenses.pop(number - 1)
        save_expenses()

        print(
            f"Deleted {deleted['category']} expense "
            f"of ₹{deleted['amount']:.2f}."
        )

    except ValueError:
        print("Please enter a valid expense number!")


# Search expenses
def search_expenses():
    if not expenses:
        print("No expenses found!")
        return

    print("\n1. Search by Category")
    print("2. Search by Description")

    choice = input("Enter your choice: ").strip()

    if choice == "1":
        key = "category"
    elif choice == "2":
        key = "description"
    else:
        print("Invalid choice!")
        return

    search = input("Enter search text: ").strip().lower()

    if not search:
        print("Search cannot be empty!")
        return

    found = False

    for index, expense in enumerate(expenses, start=1):
        if search in expense.get(key, "").lower():
            print(f"\nExpense {index}")
            print(f"Amount: ₹{expense['amount']:.2f}")
            print("Category:", expense["category"])
            print("Description:", expense["description"])
            print("Date:", expense.get("date", "Date unavailable"))
            found = True

    if not found:
        print("No matching expenses found!")


# Expense analytics
def expense_analytics():
    if not expenses:
        print("No expenses found!")
        return

    amounts = [expense["amount"] for expense in expenses]

    print("\n===== EXPENSE ANALYTICS =====")
    print(f"Total spending: ₹{sum(amounts):.2f}")
    print(f"Highest expense: ₹{max(amounts):.2f}")
    print(f"Lowest expense: ₹{min(amounts):.2f}")
    print(f"Average expense: ₹{sum(amounts) / len(amounts):.2f}")
    print(f"Number of expenses: {len(expenses)}")

    highest = max(expenses, key=lambda e: e["amount"])
    lowest = min(expenses, key=lambda e: e["amount"])

    print(
        f"Highest expense category: {highest['category']}"
    )
    print(
        f"Lowest expense category: {lowest['category']}"
    )


# Monthly expense summary
def monthly_summary():
    if not expenses:
        print("No expenses found!")
        return

    month = input("Enter month (YYYY-MM): ").strip()

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid format! Use YYYY-MM.")
        return

    matching = [
        expense for expense in expenses
        if expense.get("date", "").startswith(month)
    ]

    if not matching:
        print("No expenses found for this month!")
        return

    total = sum(expense["amount"] for expense in matching)

    print(f"\n===== SUMMARY FOR {month} =====")
    print(f"Number of expenses: {len(matching)}")
    print(f"Total spending: ₹{total:.2f}")

    summary = {}

    for expense in matching:
        category = expense["category"]
        summary[category] = (
            summary.get(category, 0) + expense["amount"]
        )

    print("\nCategory-wise spending:")

    for category, amount in summary.items():
        print(f"{category}: ₹{amount:.2f}")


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
    print("9. Expense Analytics")
    print("10. Monthly Summary")
    print("11. Exit")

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
        expense_analytics()
    elif choice == "10":
        monthly_summary()
    elif choice == "11":
        print("Thank you for using Expense Tracker!")
        break
    else:
        print("Invalid choice! Please try again.")
