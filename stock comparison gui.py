"""
Stock Comparison Chart

| Enter up to 6 stocks and a date range to see each stock's
| cumulative % price change plotted against the Dow Jones Industrial
| Average and S&P 500 over the same period.
"""

import csv
import datetime
import math
from calendar import monthrange

import matplotlib

matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import yfinance as yf

from guizero import *

INDEX_TICKERS = {'^DJI': 'Dow Jones', '^GSPC': 'S&P 500'}
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
          'August', 'September', 'October', 'November', 'December']
YEARS = [str(year) for year in range(1970, datetime.date.today().year + 1)]
STOCK_TICKERS_FILE = 'stock_tickers.txt'
NO_SELECTION = ''


def load_stocks(file=STOCK_TICKERS_FILE):
    """Returns a dict mapping stock name -> ticker, loaded from `path`."""
    with open(file, newline='', encoding='utf-8') as f:
        return {name: ticker for name, ticker in csv.reader(f) if name}


def days_in_month(year, month):
    return monthrange(year, month)[1]


def build_date(year_str, month_str, day_str):
    return datetime.date(int(year_str), MONTHS.index(month_str) + 1,
                         int(day_str))


def validate_date_range(start, end):
    today = datetime.date.today()
    if start > today or end > today:
        return 'Dates cannot be in the future'
    if end <= start:
        return 'End date must be after start date'
    return None


def fetch_price_series(ticker, start, end):
    """
    Returns a pandas Series of daily closing prices for `ticker` between
    `start` and `end` (inclusive), or None if no data was available
    (unrecognized ticker, no trading data in range, network error, etc.).
    """
    try:
        # yfinance's `end` is exclusive, so add a day to include it
        history = yf.Ticker(ticker).history(
            start=start, end=end + datetime.timedelta(days=1))
    except Exception:
        return None

    if history.empty:
        return None
    return history['Close']


def normalize_to_pct_change(series):
    """
    Converts a raw price Series into cumulative % change from its first
    value, so series with very different price scales (e.g., a $50 stock
    and the ~40,000-point Dow) can be compared on the same chart.
    """
    if series is None or len(series) < 2:
        return None

    first = float(series.iloc[0])
    if first == 0 or math.isnan(first):
        return None

    return (series / first - 1) * 100


def build_series_for_plot(tickers, start, end):
    """
    Fetches and normalizes each of the `tickers` plus the Dow and S&P 500,
    fetching each independently so one bad ticker doesn't block the rest.

    Returns (series_by_label, warnings): series_by_label is a dict of
    {display_label: normalized Series} for tickers that returned data;
    warnings are a list of messages for the ones that didn't.
    """
    requests = ([(ticker, ticker) for ticker in tickers] +
                list(INDEX_TICKERS.items()))

    series_by_label = {}
    warnings = []
    for ticker, label in requests:
        normalized = normalize_to_pct_change(
            fetch_price_series(ticker, start, end))
        if normalized is None:
            warnings.append(f'{label}: no data found '
                            f'(check the ticker symbol)')
        else:
            series_by_label[label] = normalized

    return series_by_label, warnings


def draw_chart(figure, series_by_label):
    figure.clear()
    ax = figure.add_subplot(111)

    index_labels = set(INDEX_TICKERS.values())
    for label, series in series_by_label.items():
        line_style = ':' if label in index_labels else '-'
        ax.plot(series.index, series.values,
                label=label, linestyle=line_style)

    ax.axhline(0, color='gray', linewidth=0.8, linestyle='--')
    ax.set_xlabel('Date')
    ax.set_ylabel('Cumulative % Change')
    ax.set_title('Stock Trend Comparison')
    ax.legend()
    ax.grid(True, alpha=0.3)
    figure.autofmt_xdate()


def main():
    stocks_by_name = load_stocks()

    def selected_tickers():
        return [stocks_by_name[combo_.value]
                for combo_ in ticker_combos if combo_.value != NO_SELECTION]

    def on_ticker_change(changed_combo):
        # prevent the same stock being chosen in more than one combo
        if changed_combo.value == NO_SELECTION:
            return
        duplicate = any(combo_ is not changed_combo
                        and combo_.value == changed_combo.value
                        for combo_ in ticker_combos)
        if duplicate:
            name = changed_combo.value
            changed_combo.value = NO_SELECTION
            app.error('Duplicate Stock',
                      f'{name} is already selected in another slot')

    def make_ticker_change_handler(combo_):
        # guizero decides how many arguments to call a Combo's command
        # with by counting the callback's parameters, ignoring defaults -
        # so a zero-arg closure is needed to bind `combo` safely rather
        # than a `lambda c=combo: ...` default argument
        def handler():
            on_ticker_change(combo_)

        return handler

    def refresh_day_combo(year_combo, month_combo, day_combo):
        # keeps the Day combo's options limited to what's valid for the
        # currently selected month/year (leap-year aware), so the user
        # can never select an impossible date like Feb 30
        max_day = days_in_month(int(year_combo.value),
                                MONTHS.index(month_combo.value) + 1)
        current_day = int(day_combo.value) if day_combo.value else 1
        new_day = min(current_day, max_day)

        day_combo.clear()
        for day in range(1, max_day + 1):
            day_combo.append(str(day))
        day_combo.value = str(new_day)

    def on_plot():
        status.value = ''

        tickers = selected_tickers()
        if not tickers:
            app.error('No Stock Selected', 'Select at least one stock')
            return

        start = build_date(start_year.value, start_month.value,
                           start_day.value)
        end = build_date(end_year.value, end_month.value, end_day.value)

        date_error = validate_date_range(start, end)
        if date_error:
            app.error('Invalid Date Range', date_error)
            return

        # give the status message a chance to paint before the
        # (blocking) network calls in build_series_for_plot run
        status.value = 'Fetching data...'
        app.update()

        series_by_label, warnings = build_series_for_plot(
            tickers, start, end)
        if not series_by_label:
            status.value = ''
            app.error('No Data Retrieved',
                      'No data could be retrieved for the selected '
                      'tickers/date range. Check your internet '
                      'connection and ticker symbols.')
            return

        draw_chart(figure, series_by_label)
        canvas.draw()

        if warnings:
            status.value = 'Plotted with warnings: ' + '; '.join(warnings)
        else:
            status.value = 'Plotted successfully.'

    app = App(title='Stock Comparison Chart', width=1000, height=750)

    stock_names = [NO_SELECTION] + list(stocks_by_name)

    Text(app, text='Select up to 6 stocks (each stock only once)')
    ticker_box = Box(app, layout='grid')
    ticker_combos = []
    for i in range(6):
        Text(ticker_box, text=f'Stock {i + 1}', grid=[i, 0])
        combo = Combo(ticker_box, options=stock_names,
                      selected=NO_SELECTION, grid=[i, 1])
        ticker_combos.append(combo)

    for combo in ticker_combos:
        combo.update_command(make_ticker_change_handler(combo))

    Box(app, height=10, width=10)

    today = datetime.date.today()
    try:
        default_start = today.replace(year=today.year - 1)
    except ValueError:
        # today is Feb 29 and last year wasn't a leap year
        default_start = today.replace(year=today.year - 1, day=28)

    date_box = Box(app, layout='grid')
    Text(date_box, text='Start Date', grid=[0, 0])
    start_month = Combo(date_box, options=MONTHS,
                        selected=MONTHS[default_start.month - 1],
                        grid=[0, 1])
    start_day = Combo(date_box, options=[str(d) for d in range(1, 32)],
                      selected=str(default_start.day), grid=[1, 1])
    start_year = Combo(date_box, options=YEARS,
                       selected=str(default_start.year), grid=[2, 1])

    Text(date_box, text='End Date', grid=[0, 2])
    end_month = Combo(date_box, options=MONTHS,
                      selected=MONTHS[today.month - 1], grid=[0, 3])
    end_day = Combo(date_box, options=[str(d) for d in range(1, 32)],
                    selected=str(today.day), grid=[1, 3])
    end_year = Combo(date_box, options=YEARS, selected=str(today.year),
                     grid=[2, 3])

    # built last so the callbacks can already see the combos above
    start_month.update_command(
        lambda: refresh_day_combo(start_year, start_month, start_day))
    start_year.update_command(
        lambda: refresh_day_combo(start_year, start_month, start_day))
    end_month.update_command(
        lambda: refresh_day_combo(end_year, end_month, end_day))
    end_year.update_command(
        lambda: refresh_day_combo(end_year, end_month, end_day))

    # correct the initial Day options in case the default month/year
    # combination doesn't actually have 31 days
    refresh_day_combo(start_year, start_month, start_day)
    refresh_day_combo(end_year, end_month, end_day)

    Box(app, height=10, width=10)
    PushButton(app, text='Plot', command=on_plot)

    status = Text(app, text='', width='fill')

    chart_box = Box(app, width='fill', height='fill')
    figure = Figure(figsize=(9, 5), dpi=100)
    canvas = FigureCanvasTkAgg(figure, master=chart_box.tk)
    canvas.get_tk_widget().pack(fill='both', expand=True)

    app.display()


if __name__ == '__main__':
    main()
