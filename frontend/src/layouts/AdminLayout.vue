<template>
  <div class="app-shell">
    <SiteNav :links="adminLinks" subtitle="管理后台" home="/admin/dashboard" />
    <RouterView />
  </div>
</template>

<script setup lang="ts">
import { RouterView } from 'vue-router'
import SiteNav from '../components/SiteNav.vue'
import { adminLinks } from '../nav'
</script>