const rates = { DZ: 19, FR: 20 };

function sum(values) {
  let result = 0;
  for (let i = 0; i < values.length; i++) result += values[i];
  return result;
}

function withTax(price, country) {
  return price * (1 + (rates[country] ?? 0) / 100);
}

function average(values) {
  if (!values.length) return 0;
  return sum(values) / values.length;
}

function parseOrder(line) {
  const parts = line.split(";");
  return { name: parts[0], price: Number(parts[1] ?? 0), count: Number(parts[2] ?? 0) };
}

function lineTotal(orders) {
  let result = 0;
  for (const order of orders) result += Number(order.price) * Number(order.count);
  return result;
}

function greeting(name) {
  const safe = String(name).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  return "<h1>Hello " + safe + "</h1>";
}

function canVote(age) {
  return age >= 18;
}

module.exports = { sum, withTax, average, parseOrder, lineTotal, greeting, canVote };
