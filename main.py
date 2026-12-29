
import json
from datetime import date, datetime


# Load expenses from JSON
def load_expenses():
    try:
        with open("expenses.json", "r") as file:
            data = json.load(file)

            if isinstance(data, list):
                return data

            print("Invalid expense data format. Starting empty.")
            return []

    except FileNotFoundError:
        return []

    except json.JSONDecodeError:
        print("Warning: expenses.json contains invalid JSON.")
        return []

    except OSError as error:
        print("Could not read expenses:", error)
        return []


# Save expenses to JSON
def save_expenses():
    try:
        with open("expenses.json", "w") as file:
            json.dump(expenses, file, indent=4)

    except OSError as error:
        print("Could not save expenses:", error)


# Get a valid positive amount
def get_valid_amount(prompt):
    while True:
        try:
            amount = float(input(prompt))

            if amount <= 0:
                print("Amount must be greater than zero!")
            else:
                return amount

        except ValueError:
            print("Invalid input! Please enter a number.")


# Get non-empty text
def get_valid_text(prompt):
    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("This field cannot be empty!")


# Display one expense
def display_expense(index, expense):
    print(f"\nExpense {index}")
    print(f"Amount: ₹{expense['amount']:.2f}")
    print("Category:", expense["category"])
    print("Description:", expense["description"])
    print("Date:", expense.get("date", "Date unavailable"))


# Add expense
def add_expense():
    print("\n===== ADD EXPENSE =====")

    amount = get_valid_amount("Enter expense amount: ")
    category = get_valid_text("Enter category: ")
    description = get_valid_text("Enter description: ")

    expense = {
        "amount": amount,
        "category": category,
        "description": description,
        "date": str(date.today())
    }

    expenses.append(expense)
    save_expenses()

    print("Expense added successfully!")


# View all expenses
def view_expenses():
    if not expenses:
        print("No expenses found!")
        return

    print("\n===== ALL EXPENSES =====")

    for index, expense in enumerate(expenses, start=1):
        display_expense(index, expense)


# Calculate total spending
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

    search_date = input("Enter date (YYYY-MM-DD): ").strip()

    try:
        datetime.strptime(search_date, "%Y-%m-%d")
    except ValueError:
        print("Invalid date! Use YYYY-MM-DD.")
        return

    matching = [
        expense for expense in expenses
        if expense.get("date") == search_date
    ]

    if not matching:
        print("No expenses found for this date!")
        return

    print(f"\n===== EXPENSES ON {search_date} =====")

    for index, expense in enumerate(matching, start=1):
        display_expense(index, expense)

    print(
        f"\nDate total: ₹"
        f"{sum(e['amount'] for e in matching):.2f}"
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

    except ValueError:
        print("Please enter a valid whole number!")
        return

    expense = expenses[number - 1]

    print("\nLeave a field blank to keep its current value.")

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
        try:
            amount = float(new_amount)

            if amount <= 0:
                print("Amount must be greater than zero!")
                return

            expense["amount"] = amount

        except ValueError:
            print("Invalid amount!")
            return

    if new_category:
        expense["category"] = new_category

    if new_description:
        expense["description"] = new_description

    save_expenses()
    print("Expense updated successfully!")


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

    except ValueError:
        print("Please enter a valid whole number!")
        return

    expense = expenses[number - 1]

    confirm = input(
        f"Delete this expense of ₹{expense['amount']:.2f}? (yes/no): "
    ).strip().lower()

    if confirm == "yes":
        deleted = expenses.pop(number - 1)
        save_expenses()
        print(f"{deleted['category']} expense deleted!")
    else:
        print("Deletion cancelled.")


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

    matching = [
        expense for expense in expenses
        if search in expense.get(key, "").lower()
    ]

    if not matching:
        print("No matching expenses found!")
        return

    print("\n===== SEARCH RESULTS =====")

    for index, expense in enumerate(matching, start=1):
        display_expense(index, expense)


# Expense analytics
def expense_analytics():
    if not expenses:
        print("No expenses found!")
        return

    amounts = [expense["amount"] for expense in expenses]

    highest = max(expenses, key=lambda e: e["amount"])
    lowest = min(expenses, key=lambda e: e["amount"])

    print("\n===== EXPENSE ANALYTICS =====")
    print(f"Total spending: ₹{sum(amounts):.2f}")
    print(f"Highest expense: ₹{max(amounts):.2f}")
    print(f"Lowest expense: ₹{min(amounts):.2f}")
    print(f"Average expense: ₹{sum(amounts) / len(amounts):.2f}")
    print(f"Number of expenses: {len(expenses)}")
    print("Highest category:", highest["category"])
    print("Lowest category:", lowest["category"])


# Monthly summary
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

    print(f"\n===== MONTHLY SUMMARY: {month} =====")
    print("Number of expenses:", len(matching))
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
    print("\n========== EXPENSE TRACKER ==========")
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

    choice = input("\nEnter your choice: ").strip()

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
        print("Invalid choice! Please select 1-11.")
