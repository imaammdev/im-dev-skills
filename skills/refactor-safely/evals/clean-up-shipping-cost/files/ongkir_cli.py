"""python3 ongkir_cli.py WEIGHT_G REGION [MEMBER|-] [express|-] [COUPON|-]"""
import sys

from ongkir import shipping_cost


def main():
    args = sys.argv[1:] + ["-"] * 5
    weight, region, member, express, coupon = args[:5]
    print(shipping_cost(int(weight), region, None if member == "-" else member, express == "express",
                        None if coupon == "-" else coupon))


if __name__ == "__main__":
    main()
