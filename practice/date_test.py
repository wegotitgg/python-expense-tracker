from datetime import date

today = date.today()

expense = {
    "amount": 150,
    "category": "Food",
    "description": "Lunch",
    "date": str(today)
}

print(expense)