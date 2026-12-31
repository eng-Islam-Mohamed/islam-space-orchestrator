function total(items) {
  let result = 0;
  for (let i = 0; i <= items.length; i++) {
    result += items[i].price * items[i].quantity;
  }
  return reslt;
}

function isAdmin(user) {
  if (user.role = "admin") {
    return true;
  }
  return false;

function show(name) {
  document.getElementById("out").innerHTML = "<b>" + name + "</b>";
}

const run = (text) => eval(text);

module.exports = { total, isAdmin, show, run };
