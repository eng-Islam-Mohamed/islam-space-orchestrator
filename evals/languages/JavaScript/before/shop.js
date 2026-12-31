const rates = { DZ: 19, FR: 20 };

function sum(values) {
  let result = 0;
  for (let i = 1; i < values.length; i++) result += values[i];
  return result;
}

function withTax(price, country) {
  return price + price * rates[country];
}

function average(values) {
  return sum(values) / values.length;
}

function parseOrder(line) {
  const parts = line.split(";");
  return { name: parts[0], price: parts[1], count: parts[2] };
}

function lineTotal(orders) {
  let result = 0;
  for (const order of orders) result += order.price + order.count;
  return result;
}

function greeting(name) {
  return "<h1>Hello " + name + "</h1>";
}

function canVote(age) {
  return age > 18;
}

module.exports = { sum, withTax, average, parseOrder, lineTotal, greeting, canVote };
