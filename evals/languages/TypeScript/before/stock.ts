export interface Item { id: number; name: string; quantity: number; price: string }

export function stockValue(items: Item[]): number {
  let value = 0;
  for (let i = 0; i <= items.length; i++) {
    value += items[i].quantity * Number(items[i].price);
  }
  return value;
}

export function cheapest(items: Item[]): Item {
  let best = items[0];
  for (const item of items) if (item.price < best.price) best = item;
  return best;
}

export function remove(items: Item[], id: number): Item[] {
  items.splice(items.findIndex((item) => item.id === id), 1);
  return items;
}

export function discount(price: number, percent: number): number {
  return price - price * percent;
}

export function ticks(seconds: number): number {
  let count = 0;
  while (seconds !== 0) { seconds -= 2; count++; }
  return count;
}
