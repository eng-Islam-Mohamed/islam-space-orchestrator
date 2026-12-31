import { stockValue, cheapest, remove, discount, ticks } from './stock.ts';

const items = () => [{ id: 1, name: 'a', quantity: 2, price: '10' }, { id: 2, name: 'b', quantity: 1, price: '9' }];
function right(value: boolean) { if (!value) throw new Error('wrong'); }

right(stockValue(items()) === 29);
right(cheapest(items()).id === 2);
right(remove(items(), 9).length === 2);
right(remove(items(), 1).length === 1);
right(discount(200, 10) === 180);
right(ticks(5) === 3);
console.log('RIGHT');
