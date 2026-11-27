"""
Horse Race Handicapping & Odds Maker

| Generate a field of horses, handicap each one from its speed, form,
| class, jockey and post position, then turn the ratings into win
| probabilities and morning-line odds. Adjust the track takeout and
| how strongly the favorite is favored to see the odds change.
"""

import math
import random
from dataclasses import dataclass

from guizero import *


TABLE_FONT = 'Courier New'
TABLE_FONT_SIZE = 10
TABLE_HEADER = (f"  {'PP':>2}  {'Horse':<18}{'Jockey':<12}{'Wt':>4}"
                f"{'Spd':>5}{'Frm':>5}{'Cls':>5}{'Rating':>8}"
                f"{'Win %':>8}{'Odds':>7}{'$2 Win':>8}")

HORSE_NAMES = [
    'Thunder Road', 'Midnight Comet', 'Lucky Clover', 'Silver Arrow',
    'Dusty Trail', 'Gallant Fox Run', 'Rapid Rebel', 'Sea Biscuit Jr',
    'Copper Penny', 'Storm Chaser', 'Blue Moonshine', 'Iron Duke',
    'Whiskey River', 'Golden Ticket', 'Prairie Wind', 'Dancing Shadow',
    'Red Rocket', 'Last Call', 'Big Brown Bear', 'Sweet Caroline',
]

JOCKEY_NAMES = [
    'Alvarez', 'Baker', 'Castro', 'Diaz', 'Evans', 'Fontaine', 'Garcia',
    'Hughes', 'Ito', 'Jensen', 'Kelly', 'Lopez', 'Morales', 'Nash',
]

# how much each handicapping factor counts toward a horse's rating
FACTOR_WEIGHTS = {
    'speed': 0.40,
    'form': 0.25,
    'class_': 0.20,
    'jockey_skill': 0.10,
    'post_bias': 0.05,
}

FACTOR_LABELS = {
    'speed': 'Speed',
    'form': 'Form',
    'class_': 'Class',
    'jockey_skill': 'Jockey',
    'post_bias': 'Post',
}

BASE_WEIGHT = 118          # lbs; each lb above this costs rating points
WEIGHT_PENALTY = 1.0       # rating points per lb over BASE_WEIGHT

# smaller sharpness -> ratings differences matter more -> stronger favorite
SHARPNESS = {'Low': 8.0, 'Medium': 5.0, 'High': 3.0}

# standard morning-line odds ladder (odds against, as numerator/denominator)
ODDS_LADDER = [
    (1, 5), (2, 5), (1, 2), (3, 5), (4, 5), (1, 1), (6, 5), (7, 5),
    (3, 2), (8, 5), (9, 5), (2, 1), (5, 2), (3, 1), (7, 2), (4, 1),
    (9, 2), (5, 1), (6, 1), (7, 1), (8, 1), (9, 1), (10, 1), (12, 1),
    (15, 1), (20, 1), (30, 1), (50, 1), (99, 1),
]


@dataclass
class Horse:
    post: int
    name: str
    jockey: str
    speed: int
    form: int
    class_: int
    jockey_skill: int
    post_bias: int
    weight: int
    rating: float = 0.0
    probability: float = 0.0
    odds_text: str = ''
    decimal_odds: float = 0.0


def generate_field(n_horses):
    names = random.sample(HORSE_NAMES, n_horses)
    jockeys = random.sample(JOCKEY_NAMES, n_horses)

    field = []
    for i in range(n_horses):
        post = i + 1
        # inside posts get a small edge; the far outside is penalized
        post_bias = max(0, 90 - (post - 1) * 6)
        field.append(Horse(post=post,
                           name=names[i],
                           jockey=jockeys[i],
                           speed=random.randint(55, 95),
                           form=random.randint(40, 95),
                           class_=random.randint(50, 95),
                           jockey_skill=random.randint(50, 95),
                           post_bias=post_bias,
                           weight=random.randint(118, 126)))
    return field


def factor_contributions(horse, weights=FACTOR_WEIGHTS):
    return {factor: getattr(horse, factor) * w
            for factor, w in weights.items()}


def handicap(horse, weights=FACTOR_WEIGHTS):
    score = sum(factor_contributions(horse, weights).values())
    return score - (horse.weight - BASE_WEIGHT) * WEIGHT_PENALTY


def ratings_to_probabilities(ratings, sharpness):
    # softmax: subtract the max first so exp() never overflows
    top = max(ratings)
    strengths = [math.exp((r - top) / sharpness) for r in ratings]
    total = sum(strengths)
    return [s / total for s in strengths]


def apply_takeout(prob, takeout):
    # the track keeps a cut, so the posted chance of every horse is
    # inflated and the whole book adds up to more than 100%
    return min(prob * (1 + takeout), 0.99)


def to_fractional_odds(prob):
    odds_against = (1 - prob) / prob
    num, den = min(ODDS_LADDER,
                   key=lambda o: abs(math.log(o[0] / o[1])
                                     - math.log(odds_against)))
    return f'{num}-{den}'


def odds_value(odds_text):
    num, den = odds_text.split('-')
    return int(num) / int(den)


def payout_on_2(odds_text):
    # US convention: return on a $2 win ticket, stake included
    return 2 + 2 * odds_value(odds_text)


def make_odds_book(field, takeout, sharpness):
    for horse in field:
        horse.rating = handicap(horse)

    probs = ratings_to_probabilities([h.rating for h in field], sharpness)

    book_total = 0.0
    for horse, prob in zip(field, probs):
        horse.probability = prob
        posted = apply_takeout(prob, takeout)
        horse.odds_text = to_fractional_odds(posted)
        horse.decimal_odds = odds_value(horse.odds_text) + 1
        book_total += 1 / horse.decimal_odds

    return sorted(field, key=lambda h: h.post), book_total * 100


def format_row(horse, is_favorite):
    marker = '*' if is_favorite else ' '
    return (f"{marker} {horse.post:>2}  {horse.name:<18}{horse.jockey:<12}"
            f"{horse.weight:>4}{horse.speed:>5}{horse.form:>5}"
            f"{horse.class_:>5}{horse.rating:>8.1f}"
            f"{horse.probability * 100:>7.1f}%{horse.odds_text:>7}"
            f"{payout_on_2(horse.odds_text):>8.2f}")


def format_breakdown(horse):
    lines = [f"#{horse.post} {horse.name}  (jockey {horse.jockey})"]
    for factor, points in factor_contributions(horse).items():
        lines.append(f"  {FACTOR_LABELS[factor]:<7}"
                     f"{getattr(horse, factor):>3} x "
                     f"{FACTOR_WEIGHTS[factor]:.2f} = {points:5.1f}")
    penalty = (horse.weight - BASE_WEIGHT) * WEIGHT_PENALTY
    lines.append(f"  {'Weight':<7}{horse.weight:>3} lbs    = {-penalty:5.1f}")
    lines.append(f"  {'Rating':<18}= {horse.rating:5.1f}")
    return '\n'.join(lines)


def main():
    field = []

    def new_field():
        field.clear()
        field.extend(generate_field(int(size_slider.value)))
        details.value = 'Click a horse to see how it was rated.'
        refresh()

    def refresh():
        takeout = int(takeout_slider.value) / 100
        sharpness = SHARPNESS[strength_group.value]
        book, book_total = make_odds_book(field, takeout, sharpness)

        favorite = max(book, key=lambda h: h.probability)
        longshot = min(book, key=lambda h: h.probability)

        # shortest odds (the favorite) first; ties broken by win chance
        by_odds = sorted(book, key=lambda h: (h.decimal_odds, -h.probability))

        table.clear()
        for horse in by_odds:
            table.append(format_row(horse, horse is favorite))

        summary.value = (f"Favorite: {favorite.name} ({favorite.odds_text})"
                         f"    Longest shot: {longshot.name} "
                         f"({longshot.odds_text})"
                         f"    Book total: {book_total:.1f}%")

    def show_breakdown(row):
        post = int(row[1:].split()[0])
        horse = next(h for h in field if h.post == post)
        details.value = format_breakdown(horse)

    app = App(title='Handicapping & Odds Maker', width=850, height=620)

    controls = Box(app, layout='grid')
    Text(controls, text='Field size', grid=[0, 0])
    size_slider = Slider(controls, start=5, end=12, grid=[0, 1],
                         command=new_field)
    size_slider.value = 8

    Text(controls, text='Track takeout %', grid=[1, 0])
    takeout_slider = Slider(controls, start=0, end=25, grid=[1, 1],
                            command=refresh)
    takeout_slider.value = 17

    Text(controls, text='Favorite strength', grid=[2, 0])
    strength_group = ButtonGroup(controls, options=list(SHARPNESS),
                                 selected='Medium', horizontal="True",
                                 grid=[2, 1], command=refresh)

    PushButton(controls, text='New Field', grid=[3, 1], command=new_field)

    Box(app, height=10, width=10)
    summary = Text(app, text='')

    # see auto loan gui.py: left-anchor the header so its fixed-width
    # columns line up with the ListBox rows below
    header = Text(app, text=TABLE_HEADER, font=TABLE_FONT,
                  size=TABLE_FONT_SIZE, width='fill')
    header.tk.config(anchor='w')

    # ListBox width/height are in pixels; ~18 px per row fits a 12-horse field
    table = ListBox(app, scrollbar=True, width='fill', height=220,
                    command=show_breakdown)
    table.font = TABLE_FONT
    table.text_size = TABLE_FONT_SIZE

    Box(app, height=10, width=10)
    details = Text(app, text='', font=TABLE_FONT, size=TABLE_FONT_SIZE)
    details.tk.config(justify='left')

    new_field()

    app.display()


if __name__ == '__main__':
    main()
