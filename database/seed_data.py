import random

from datetime import date, timedelta
from decimal import Decimal

from faker import Faker
from sqlalchemy import text

from app.db.connection import engine


fake = Faker("en_IN")

Faker.seed(42)
random.seed(42)


TOTAL_CUSTOMERS = 5000
TOTAL_PRODUCTS = 500
TOTAL_ORDERS = 50000

BATCH_SIZE = 2000


CITIES = {
    "Lucknow": "North",
    "Delhi": "North",
    "Chandigarh": "North",
    "Jaipur": "North",
    "Mumbai": "West",
    "Pune": "West",
    "Ahmedabad": "West",
    "Bengaluru": "South",
    "Chennai": "South",
    "Hyderabad": "South",
    "Kolkata": "East",
    "Patna": "East"
}


PRODUCT_CATEGORIES = {
    "Electronics": [
        "Laptop", "Keyboard", "Monitor",
        "Headphones", "Smartphone"
    ],
    "Clothing": [
        "Shirt", "Jeans", "Jacket",
        "T-Shirt", "Sweater"
    ],
    "Home Appliances": [
        "Mixer", "Fan", "Iron",
        "Vacuum Cleaner", "Microwave"
    ],
    "Books": [
        "Python Book", "AI Book",
        "Business Book", "Novel"
    ],
    "Sports": [
        "Cricket Bat", "Football",
        "Yoga Mat", "Dumbbell"
    ]
}


PAYMENT_METHODS = [
    "UPI",
    "Credit Card",
    "Debit Card",
    "Net Banking",
    "Cash"
]


def random_date(start, end):

    days = (end - start).days

    return start + timedelta(
        days=random.randint(0, days)
    )


def insert_batches(connection, statement, records):

    for start in range(
        0, len(records), BATCH_SIZE
    ):

        batch = records[
            start:start + BATCH_SIZE
        ]

        connection.execute(
            text(statement),
            batch
        )


def seed_database():

    with engine.begin() as connection:

        # Prevent concurrent changes while seeding.

        connection.execute(
            text("""
                LOCK TABLE
                    public.customers,
                    public.products,
                    public.orders,
                    public.order_items,
                    public.payments
                IN SHARE ROW EXCLUSIVE MODE
            """)
        )

        # Refuse to seed a non-empty database.

        total_existing = connection.execute(
            text("""
                SELECT
                    (SELECT COUNT(*) FROM public.customers)
                    + (SELECT COUNT(*) FROM public.products)
                    + (SELECT COUNT(*) FROM public.orders)
                    + (SELECT COUNT(*) FROM public.order_items)
                    + (SELECT COUNT(*) FROM public.payments)
            """)
        ).scalar_one()

        if total_existing > 0:

            raise RuntimeError(
                "Database is not empty. "
                "Seeding cancelled to prevent duplicate data."
            )

        # 1. Generate customers

        print("Generating customers...")

        customers = []

        for _ in range(TOTAL_CUSTOMERS):

            city = random.choice(list(CITIES))

            customers.append({
                "customer_name": fake.name()[:100],
                "city": city,
                "region": CITIES[city],
                "signup_date": random_date(
                    date(2022, 1, 1),
                    date(2023, 12, 31)
                )
            })

        insert_batches(
            connection,
            """
            INSERT INTO public.customers
                (customer_name, city, region, signup_date)
            VALUES
                (:customer_name, :city, :region, :signup_date)
            """,
            customers
        )

        print(f"{len(customers)} customers inserted.")

        # 2. Generate products

        print("Generating products...")

        products = []

        for index in range(TOTAL_PRODUCTS):

            category = random.choice(
                list(PRODUCT_CATEGORIES)
            )

            name = random.choice(
                PRODUCT_CATEGORIES[category]
            )

            price = (
                Decimal(random.randint(10000, 5000000))
                / Decimal("100")
            )

            products.append({
                "product_name": f"{name} - Model {index + 1}",
                "category": category,
                "unit_price": price
            })

        insert_batches(
            connection,
            """
            INSERT INTO public.products
                (product_name, category, unit_price)
            VALUES
                (:product_name, :category, :unit_price)
            """,
            products
        )

        print(f"{len(products)} products inserted.")

        # Retrieve actual database IDs.

        customer_ids = connection.execute(
            text("""
                SELECT customer_id
                FROM public.customers
                ORDER BY customer_id
            """)
        ).scalars().all()

        product_records = connection.execute(
            text("""
                SELECT product_id, unit_price
                FROM public.products
                ORDER BY product_id
            """)
        ).mappings().all()

        # 3. Generate orders

        print("Generating orders...")

        orders = []

        for _ in range(TOTAL_ORDERS):

            status = random.choices(
                ["completed", "pending", "cancelled"],
                weights=[85, 10, 5],
                k=1
            )[0]

            orders.append({
                "customer_id": random.choice(customer_ids),
                "order_date": random_date(
                    date(2024, 1, 1),
                    date(2025, 12, 31)
                ),
                "order_status": status
            })

        insert_batches(
            connection,
            """
            INSERT INTO public.orders
                (customer_id, order_date, order_status)
            VALUES
                (:customer_id, :order_date, :order_status)
            """,
            orders
        )

        print(f"{len(orders)} orders inserted.")

        order_records = connection.execute(
            text("""
                SELECT order_id, order_date, order_status
                FROM public.orders
                ORDER BY order_id
            """)
        ).mappings().all()

        # 4. Generate order items

        print("Generating order items...")

        order_items = []

        order_totals = {}

        for order in order_records:

            order_id = order["order_id"]

            total_amount = Decimal("0.00")

            selected_products = random.sample(
                product_records, 3
            )

            for product in selected_products:

                quantity = random.randint(1, 5)

                unit_price = product["unit_price"]

                order_items.append({
                    "order_id": order_id,
                    "product_id": product["product_id"],
                    "quantity": quantity,
                    "unit_price": unit_price
                })

                total_amount += quantity * unit_price

            order_totals[order_id] = total_amount

        insert_batches(
            connection,
            """
            INSERT INTO public.order_items
                (order_id, product_id, quantity, unit_price)
            VALUES
                (:order_id, :product_id, :quantity, :unit_price)
            """,
            order_items
        )

        print(f"{len(order_items)} order items inserted.")

        # 5. Generate payments

        print("Generating payments...")

        payments = []

        for order in order_records:

            order_id = order["order_id"]

            if order["order_status"] == "completed":

                payment_status = random.choices(
                    ["successful", "refunded"],
                    weights=[97, 3],
                    k=1
                )[0]

            elif order["order_status"] == "pending":

                payment_status = "pending"

            else:

                payment_status = "failed"

            payments.append({
                "order_id": order_id,
                "payment_date": order["order_date"],
                "payment_method": random.choice(
                    PAYMENT_METHODS
                ),
                "payment_status": payment_status,
                "amount": order_totals[order_id]
            })

        insert_batches(
            connection,
            """
            INSERT INTO public.payments
                (
                    order_id,
                    payment_date,
                    payment_method,
                    payment_status,
                    amount
                )
            VALUES
                (
                    :order_id,
                    :payment_date,
                    :payment_method,
                    :payment_status,
                    :amount
                )
            """,
            payments
        )

        print(f"{len(payments)} payments inserted.")

    print("\nDATABASE SEEDING COMPLETED SUCCESSFULLY")

    print("Total records:", (
        len(customers)
        + len(products)
        + len(orders)
        + len(order_items)
        + len(payments)
    ))


if __name__ == "__main__":

    seed_database()
