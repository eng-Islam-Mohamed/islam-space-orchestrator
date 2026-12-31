const assert = require('assert');
const shop = require('./shop.js');

assert.equal(shop.sum([1, 2, 3]), 6);
assert.equal(shop.withTax(100, 'DZ'), 119);
assert.equal(shop.average([1, 2]), 1.5);
assert.equal(shop.average([]), 0);
assert.deepEqual(shop.parseOrder('x;5;2'), { name: 'x', price: 5, count: 2 });
assert.equal(shop.lineTotal([shop.parseOrder('x;5;2')]), 10);
assert(!shop.greeting('<b>').includes('<b>'));
assert(shop.canVote(18) && !shop.canVote(17));
console.log('RIGHT');
