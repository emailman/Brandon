"""
Create an animation of a racetrack
"""

from guizero import *

position = 0
track = []

def main():
    def move_car():
        global position
        if position < len(track) - 1:
            field[track[position]].dotty = False
            field[track[position]].color = "black"
            position += 1
            # position = (position + 1) % len(track)
            field[track[position]].dotty = True
            field[track[position]].color = "red"


    app = App(title="Off to the Races", height=400, width=800, bg="green")
    Box(app, width=1, height=50)

    field = Waffle(app, width=32, height=8, color="sienna", pad=0, bg="black")

    # Top of the track
    for x in range(2, 30):
        field[x, 1].color = "black"
        track.append((x, 1))

    # Right side of the track
    for y in range(2, 6):
        field[30, y].color = "black"
        track.append((30, y))

    # Bottom of the track
    for x in range(29, 1, -1):
        field[x, 6].color = "black"
        track.append((x, 6))

    # Left side of the track
    for y in range(5, 1, -1):
        field[1, y].color = "black"
        track.append((1, y))

    # Show car at the start of the track
    field[2, 1].dotty = True
    field[2, 1].color = "red"

    # Animate the car once around the track
    app.repeat(100, move_car)

    app.display()

if __name__ == "__main__":
    main()