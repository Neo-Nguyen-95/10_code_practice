#!/usr/bin/env python3

# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "ucimlrepo==0.0.7",
# ]
# ///

# Practice script with https://realpython.com/python-script-structure/

from ucimlrepo import fetch_ucirepo

IRIS_DATASET_ID = 53

def main():
    print("Fetching Iris dataset from UCI Machine Learning Repository...")
    iris = fetch_ucirepo(id=IRIS_DATASET_ID)
    print("Iris dataset fetched successfully!")
    print(iris.variables)

if __name__ == "__main__":
    main()
