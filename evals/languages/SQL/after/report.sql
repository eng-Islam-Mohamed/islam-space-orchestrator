-- Total spent by each customer, the largest first. Customers without orders show 0.
SELECT c.name, COALESCE(SUM(o.price), 0) AS total
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name
ORDER BY total DESC;
