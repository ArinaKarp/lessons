"""Task 5.1: city and shortest arrival time, one pair per output line."""
import sys

if __package__:
    from .algorithms import parse_exam, truck_arrivals
else:
    from algorithms import parse_exam, truck_arrivals


def main():
    for city, time in truck_arrivals(parse_exam(sys.stdin.read())):
        print(city, time)


if __name__ == "__main__":
    main()
