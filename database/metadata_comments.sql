BEGIN;

-- Table descriptions

COMMENT ON TABLE public.customers IS
'Customer information including names, cities,
geographical regions and registration dates.';

COMMENT ON TABLE public.products IS
'Product catalog containing product names,
categories and current unit prices.';

COMMENT ON TABLE public.orders IS
'Customer orders containing order dates,
order status and customer relationships.';

COMMENT ON TABLE public.order_items IS
'Individual products purchased in each order,
including quantity and unit price at purchase.';

COMMENT ON TABLE public.payments IS
'Payment transactions containing payment amounts,
methods, dates and transaction status.';


-- Customer column descriptions

COMMENT ON COLUMN public.customers.customer_name IS
'Name of the customer or buyer.';

COMMENT ON COLUMN public.customers.city IS
'City or geographical location of the customer,
used for city-wise business analysis.';

COMMENT ON COLUMN public.customers.region IS
'Geographical region of the customer.';

COMMENT ON COLUMN public.customers.signup_date IS
'Customer registration or signup date.';


-- Product column descriptions

COMMENT ON COLUMN public.products.product_name IS
'Name of the product or item.';

COMMENT ON COLUMN public.products.category IS
'Product category or classification.';

COMMENT ON COLUMN public.products.unit_price IS
'Current catalog price of a single product unit.';


-- Order column descriptions

COMMENT ON COLUMN public.orders.order_date IS
'Date when the order was placed.
Used for monthly and yearly order analysis
and order-date-based revenue analysis.';

COMMENT ON COLUMN public.orders.order_status IS
'Current order status such as completed,
pending or cancelled.';


-- Order item column descriptions

COMMENT ON COLUMN public.order_items.quantity IS
'Number of product units purchased in an order.
Used for sales volume analysis.';

COMMENT ON COLUMN public.order_items.unit_price IS
'Price per product unit at the time of purchase.
Quantity multiplied by unit price gives
the gross order item value.';


-- Payment column descriptions

COMMENT ON COLUMN public.payments.amount IS
'Payment transaction amount.
Successful payment amounts are used to
calculate received revenue.';

COMMENT ON COLUMN public.payments.payment_status IS
'Transaction status such as successful,
pending, failed or refunded.
Used to identify successful payments
for received revenue calculations.';

COMMENT ON COLUMN public.payments.payment_date IS
'Date of the payment transaction.
Used for payment-date-based financial analysis.';

COMMENT ON COLUMN public.payments.payment_method IS
'Method used by the customer to make payment.';

COMMIT;