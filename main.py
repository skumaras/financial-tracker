import transaction_management
import category_management
import budget_planning
import reporting

def display_menu():
    print("--- Financial Tracker Menu ---")
    print("1. Manage Transactions")
    print("2. Manage Categories")
    print("3. Budget Planning")
    print("4. Generate Reports")
    print("5. Exit")

def main():
    while True:
        display_menu()
        choice = input("Please enter your choice: ")

        if choice == '1':
            transaction_management.manage_transactions()
        elif choice == '2':
            category_management.manage_categories()
        elif choice == '3':
            budget_planning.planning_budget()
        elif choice == '4':
            reporting.generate_reports()
        elif choice == '5':
            print("Exiting the application.")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == '__main__':
    main()