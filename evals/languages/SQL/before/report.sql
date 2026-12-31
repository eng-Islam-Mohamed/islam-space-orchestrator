-- Total spent by each customer, the largest first. Customers without orders show 0.
SELEC c.name, SUM(o.price) AS total
FORM customers c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.name
ORDER BY total ASC;
