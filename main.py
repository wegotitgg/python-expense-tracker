
import json

# Load existing expenses
def load_expenses():
    try:
        with open("expenses.json", "r") as file:
            return json.load(file)

    except FileNotFoundError:
        return []


# Save expenses permanently
def save_expenses():
    with open("expenses.json", "w") as file:
        json.dump(expenses, file, indent=4)


# Add a new expense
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
            "description": description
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
        print("Amount:", expense["amount"])
        print("Category:", expense["category"])
        print("Description:", expense["description"])


# Calculate total expenses
def total_expenses():
    total = 0

    for expense in expenses:
        total += expense["amount"]

    print(f"Total spending: ₹{total:.2f}")


# Show category-wise spending
def category_summary():
    if not expenses:
        print("No expenses found!")
        return

    summary = {}

    for expense in expenses:
        category = expense["category"]

        if category in summary:
            summary[category] += expense["amount"]
        else:
            summary[category] = expense["amount"]

    print("\n===== CATEGORY SUMMARY =====")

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
    print("5. Exit")

    choice = input("Enter your choice: ")

    if choice == "1":
        add_expense()

    elif choice == "2":
        view_expenses()

    elif choice == "3":
        total_expenses()

    elif choice == "4":
        category_summary()

    elif choice == "5":
        print("Thank you for using Expense Tracker!")
        break

    else:
        print("Invalid choice! Please try again.")
