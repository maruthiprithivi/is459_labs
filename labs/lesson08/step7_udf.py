"""Step 7 · Python functions in a Spark job (homework, about 4 minutes)
One voucher rule, written three ways: orders of S$120 or more get 12% off. A Python UDF sends every
row to a Python process and back. A pandas UDF sends batches of rows. Built-in functions never
leave Spark's Java process.

Run:  python labs/lesson08/step7_udf.py
"""
import pandas as pd
from pyspark.sql import functions as F

from nightly import Watch, arguments, finish, get_spark, make_data, tables


def voucher(amount):
    return amount * 0.88 if amount >= 120 else amount


def voucher_batch(amount: pd.Series) -> pd.Series:
    return amount.where(amount < 120, amount * 0.88)


def main():
    args = arguments(__doc__)
    make_data(args.orders)
    spark = get_spark("step7-udf")
    orders, _ = tables(spark)
    amount = F.col("amount")
    ways = [("Python UDF", F.udf(voucher, "double", useArrow=False)(amount)),
            ("pandas UDF", F.pandas_udf(voucher_batch, "double")(amount)),
            ("built-in when()", F.when(amount >= 120, amount * 0.88).otherwise(amount))]
    for _, net in ways:                                         # warm-up: start the Python workers
        orders.limit(1000).select(net).collect()

    print(f"   {'Voucher rule as':<18}{'Time':>8}   Sales after vouchers")
    answers = set()
    for name, net in ways:
        with Watch(spark) as job:
            sales = orders.agg(F.sum(net.cast("decimal(18,6)"))).first()[0]
        answers.add(round(sales, 2))
        print(f"   {name:<18}{job.seconds:>6.1f} s   S${sales:,.2f}")
    print(f"\nSame answer from all three? {'Yes' if len(answers) == 1 else 'No'}")
    finish(spark, args.hold)


if __name__ == "__main__":
    main()
