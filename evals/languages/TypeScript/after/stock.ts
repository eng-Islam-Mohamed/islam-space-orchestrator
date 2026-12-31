export interface Item { id: number; name: string; quantity: number; price: string }

export function stockValue(items: Item[]): number {
  let value = 0;
  for (let i = 0; i < items.length; i++) {
    const price = Number(items[i].price);
    if (!Number.isFinite(price)) continue;
    value += items[i].quantity * price;
  }
  return value;
}

export function cheapest(items: Item[]): Item {
  if (items.length === 0) throw new Error('No items');
  let best = items[0];
  for (const item of items) if (Number(item.price) < Number(best.price)) best = item;
  return best;
}

export function remove(items: Item[], id: number): Item[] {
  const index = items.findIndex((item) => item.id === id);
  if (index >= 0) items.splice(index, 1);
  return items;
}

export function discount(price: number, percent: number): number {
  return price - price * (percent / 100);
}

export function ticks(seconds: number): number {
  let count = 0;
  if (!Number.isFinite(seconds) || seconds <= 0) return 0;
  while (seconds > 0) { seconds -= 2; count++; }
  return count;
}
