<template>
  <div>
    <p v-html="name"></p>
    <li v-for="item in items">{{ item.price }}</li>
    <p>Total: {{ totl }}</p>
    <button @click="add">Add</button>
  </div>
</template>

<script>
export default {
  props: ["items", "name"],
  data: { count: 0 },
  computed: {
    total() {
      let result = 0;
      for (let i = 0; i <= this.items.length; i++) {
        result += this.items[i].price;
      }
      return result;
    }
  },
  methods: {
    add() { count++; }
  }
}
</script>
