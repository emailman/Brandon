"""
Auto Loan Calculator (console version)

| Enter a loan amount, interest rate (1-10%), and a term
| (2, 5, or 10 years), and see the monthly payment along with a
| full monthly payment (amortization) table.
"""

TABLE_HEADER = (f"{'Pmt #':>6}  {'Payment':>10}  "
               f"{'Principal':>10}  {'Interest':>9}  {'Balance':>11}")


def calc_monthly_payment(principal, annual_rate, term_years):
    monthly_rate = annual_rate / 100 / 12
    n_payments = term_years * 12
    return principal * monthly_rate / (1 - (1 + monthly_rate) ** -n_payments)


def build_payment_table(principal, annual_rate, term_years):
    monthly_rate = annual_rate / 100 / 12
    n_payments = term_years * 12
    payment = (
        float(calc_monthly_payment(principal, annual_rate, term_years)))

    rows = []
    balance = principal
    for month in range(1, n_payments + 1):
        interest = float(balance * monthly_rate)
        principal_paid = float(payment - interest)
        balance -= principal_paid

        # absorb rounding drift on the final payment
        if month == n_payments:
            balance = 0.0

        rows.append(f"{month:>6}  {payment:>10,.2f}  "
                    f"{principal_paid:>10,.2f}  {interest:>9,.2f}  "
                    f"{balance:>11,.2f}")

    return rows


def main():
    while True:
        try:
            thousands = int(input('Enter loan amount in thousands '
                                  '(10-100): '))
            if 10 <= thousands <= 100:
                break
            else:
                print('Please enter a whole number from 10 to 100')
        except ValueError:
            print('Please enter a whole number from 10 to 100')
    principal = thousands * 1000

    while True:
        try:
            annual_rate = int(input('Enter interest rate percent (1-10): '))
            if 1 <= annual_rate <= 10:
                break
            else:
                print('Please enter a whole number from 1 to 10')
        except ValueError:
            print('Please enter a whole number from 1 to 10')

    while True:
        try:
            term_years = int(input('Enter term in years (2, 5, or 10): '))
            if term_years in (2, 5, 10):
                break
            else:
                print('Please enter 2, 5, or 10')
        except ValueError:
            print('Please enter 2, 5, or 10')

    payment = (
        float(calc_monthly_payment(principal, annual_rate, term_years)))
    print(f'\nMonthly Payment: ${payment:,.2f}\n')

    print(TABLE_HEADER)
    for row in build_payment_table(principal, annual_rate, term_years):
        print(row)

    total_interest = payment * (term_years * 12) - principal
    print(f'Total Interest Paid: ${total_interest:,.2f}')


if __name__ == '__main__':
    main()
