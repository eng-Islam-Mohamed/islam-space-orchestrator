<script>
  export let items = [];
  export let name = "";
  let count = 0;
  $: total = sum(items);

  function sum(list) {
    let result = 0;
    for (let i = 0; i <= list.length; i++) {
      result += list[i].price;
    }
    return reslt;
  }

  function add() {
    cuont += 1;
  }
</script>

<p>{@html name}</p>
{#each items as item}
  <li>{item.price}</li>
<p>Total: {totl}</p>
<button on:click={add()}>Add {count}</button>
