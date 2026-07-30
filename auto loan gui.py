"""
Auto Loan Calculator

| Enter a loan amount, pick an interest rate (1-10%) and a term
| (2, 5, or 10 years), and see the monthly payment along with a
| full monthly payment (amortization) table.
"""

from tkinter import IntVar, Spinbox, TclError

from guizero import *


TABLE_FONT = 'Courier New'
TABLE_FONT_SIZE = 10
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
    def calculate():
        try:
            thousands = amount_var.get()
            if not (10 <= thousands <= 100):
                raise ValueError
        except (ValueError, TclError):
            # typing a new amount can pass through an invalid in-between
            # state (e.g. an empty box), so just skip the refresh
            return
        principal = thousands * 1000

        annual_rate = int(rate_slider.value)
        term_years = int(term_group.value)

        payment = (
            float(calc_monthly_payment(principal, annual_rate, term_years)))
        payment_label.value = f"Monthly Payment: ${payment:,.2f}"

        table.clear()
        for row in build_payment_table(principal, annual_rate, term_years):
            table.append(row)

        total_interest = payment * (term_years * 12) - principal
        table.append(f"Total Interest Paid: ${total_interest:,.2f}")

    def refresh():
        rate_label.value = f"Interest Rate: {rate_slider.value}%"
        calculate()

    app = App(title='Auto Loan Calculator', width=500, height=600)

    Text(app, text='Loan Amount ($ in thousands, 10-100)')
    amount_box = Box(app)

    Box(app, height=10, width=10)
    rate_label = Text(app, text='Interest Rate: 5%')
    rate_slider = Slider(app, start=1, end=10, command=refresh)
    rate_slider.value = 5

    Box(app, height=10, width=10)
    Text(app, text='Term (years)')
    term_group = ButtonGroup(app, options=[2, 5, 10], selected='5',
                             horizontal=True, command=refresh)

    Box(app, height=10, width=10)
    payment_label = Text(app, text='Monthly Payment: $0.00')

    # each column label is already right-justified within TABLE_HEADER's
    # fixed-width fields (matching the row format below); anchoring the
    # whole line at the left, same as the ListBox's own rows, keeps those
    # columns lined up regardless of window width
    header = Text(app, text=TABLE_HEADER, font=TABLE_FONT,
                 size=TABLE_FONT_SIZE, width='fill')
    header.tk.config(anchor='w', justify='left')

    table = ListBox(app, scrollbar=True, width='fill', height='fill')
    table.font = TABLE_FONT
    table.text_size = TABLE_FONT_SIZE

    # built last so refresh()/calculate() can already see the widgets
    # above (rate_slider, term_group, payment_label, table) they use
    amount_var = IntVar(value=20)
    Spinbox(amount_box.tk, from_=10, to=100, increment=5,
           textvariable=amount_var, width=10, justify='center').pack()
    amount_var.trace_add('write', lambda *args: refresh())

    calculate()

    app.display()


if __name__ == '__main__':
    main()
