<template>
  <template v-if="route.path !== '/login'">
    
    <header class="top-nav cell-shaded">
      <div class="nav-left">
        <button type="button" @click="showMenuModal = true" class="hamburger-btn" aria-label="Abrir menú">
          <i class="fa-solid fa-bars menu-icon"></i>
        </button>
      </div>
      <div class="nav-center">
        <h1 class="brand-title">AutoCare</h1>
      </div>
      <div class="nav-right">
        <button type="button" @click="handleLogout" class="logout-btn cell-shaded">
          SALIR <i class="fa-solid fa-power-off"></i>
        </button>
      </div>
    </header>

    <SidebarMenu :show="showMenuModal" @close="showMenuModal = false" />

  </template>

  <RouterView />
  <ToastContainer />
</template>

<script setup>
import { ref } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import SidebarMenu from '@/components/SideBarMenuModal.vue'
import ToastContainer from '@/components/ToastContainer.vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const showMenuModal = ref(false)

const handleLogout = () => {
  authStore.logout()
  router.push('/login')
}
</script>

<style>

body {
  font-family: sans-serif;
  margin: 0;
  padding: 0;
  background-color: #1a1a1a;
}


.top-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  box-sizing: border-box;
  width: 100%;
  background: #111; 
  padding: 15px 30px;
  border-bottom: 4px solid #fff;
}

.nav-left,
.nav-right {
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.nav-center {
  min-width: 0;
}

.brand-title {
  font-family: 'Orbitron', sans-serif;
  font-style: italic;
  font-size: 3rem;
  color: #00e5ff; 
  margin: 0;
  -webkit-text-stroke: 1.5px #000;
  text-shadow: 3px 3px 0 #000;
}

.hamburger-btn {
  background: none;
  border: none;
  color: #00ff66;
  cursor: pointer;
  padding: 5px;
  transition: transform 0.2s;
}
.hamburger-btn:hover { transform: scale(1.1); }
.menu-icon { font-size: 35px; }

.logout-btn {
  background: #ff00ff; 
  color: #000;
  font-family: 'Bangers', cursive;
  font-size: 1.2rem;
  padding: 8px 20px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  border: 3px solid #000;
  white-space: nowrap;
  transition: transform 0.2s;
}
.logout-btn:hover {
  transform: translate(-3px, -3px);
  box-shadow: 6px 6px 0 #000;
}

@media (max-width: 640px) {
  .top-nav {
    padding: 10px 14px;
  }

  .brand-title {
    font-size: 1.75rem;
    -webkit-text-stroke: 1px #000;
  }

  .hamburger-btn {
    min-width: 40px;
    min-height: 40px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .menu-icon {
    font-size: 26px;
  }

  .logout-btn {
    padding: 7px 12px;
    font-size: 1rem;
    gap: 6px;
    min-height: 40px;
  }
}

@media (max-width: 380px) {
  .brand-title {
    font-size: 1.45rem;
  }

  .logout-btn {
    padding: 6px 10px;
    font-size: 0.9rem;
  }
}
</style>