interface Item { price: number; quantity: number }

export function total(items: Item[]): string {
  let result = 0;
  for (let i = 0; i <= items.length; i++) {
    result += items[i].price * items[i].quantity;
  }
  return reslt;
}

export function discount(price: number, percent: number): number {
  return price - price * percent;
}

export async function load(id: string): Promise<Item> {
  const answer = fetch("/api/items/" + id);
  return answer.json(;
}
