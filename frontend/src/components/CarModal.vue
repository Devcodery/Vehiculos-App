<template>
  <div class="modal-overlay" @click.self="cerrar">
    <div class="modal-content cell-shaded">
      
      <header class="modal-header">
        <h2 class="modal-title"><i class="fa-solid fa-car"></i> REGISTRAR AUTO</h2>
        <button type="button" @click="cerrar" class="close-btn" aria-label="Cerrar"><i class="fa-solid fa-xmark"></i></button>
      </header>
      
      <form @submit.prevent="saveCar" class="comic-form">
        <div class="form-grid">
          <div class="input-group">
            <label class="label-form" for="marca">Marca:</label>
            <input class="input-form" id="marca" v-model="carForm.marca" type="text" required placeholder="Ej: Nissan">
          </div>

          <div class="input-group">
            <label class="label-form" for="modelo">Modelo:</label>
            <input class="input-form" id="modelo" v-model="carForm.modelo" type="text" required placeholder="Ej: Skyline R34">
          </div>

          <div class="input-group">
            <label class="label-form" for="matricula">Matrícula:</label>
            <input class="input-form" id="matricula" v-model="carForm.matricula" type="text" required placeholder="Ej: GTR-001">
          </div>

          <div class="input-group">
            <label class="label-form" for="kilometraje">Kilometraje:</label>
            <input class="input-form" id="kilometraje" v-model="carForm.kilometraje" type="number" required min="0" placeholder="Ej: 15000">
          </div>

          <div class="input-group">
            <label class="label-form" for="alias">Alias:</label>
            <input class="input-form" id="alias" v-model="carForm.alias" type="text" placeholder="Ej: Godzilla">
          </div>
        </div>

        <div class="input-group upload-group">
          <label class="label-form" for="foto">Foto del Vehículo:</label>
          <input id="foto" type="file" @change="handleFileUpload" accept="image/*" class="file-input cell-shaded">
        </div>

        <div class="modal-actions">
          <button type="button" class="cancel-btn cell-shaded" @click="cerrar">
            CANCELAR
          </button>
          <button type="submit" class="save-btn cell-shaded">
            <i class="fa-solid fa-floppy-disk"></i> GUARDAR
          </button>
        </div>
      </form>

    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import api from '@/services/api'
import { useNotificationStore } from '@/stores/notification'

const emit = defineEmits(['close', 'refreshGarage'])
const notificationStore = useNotificationStore()

const carForm = ref({
  marca: '',
  modelo: '',
  matricula: '',
  kilometraje: 0,
  alias: '',
  foto: null
})

const handleFileUpload = (event) => {
  const file = event.target.files[0]
  if (file) {
    carForm.value.foto = file
  }
}

const cerrar = () => {
  emit('close')
}

const saveCar = async () => {
  try {
    const formData = new FormData()
    formData.append('marca', carForm.value.marca)
    formData.append('modelo', carForm.value.modelo)
    formData.append('matricula', carForm.value.matricula)
    formData.append('kilometraje', carForm.value.kilometraje)
    formData.append('alias', carForm.value.alias || "")
    
    if (carForm.value.foto) {
      formData.append('archivo_foto', carForm.value.foto)
    }

    await api.post('/vehiculos/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })

    notificationStore.showSuccess("¡Vehículo registrado con éxito!")
    emit('refreshGarage')
    cerrar()

  } catch (error) {
    console.error("Error al guardar el coche:", error)
    notificationStore.showError("Hubo un error al guardar el vehículo. Revisa la consola.")
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100vh;
  height: 100dvh;
  padding: 12px;
  box-sizing: border-box;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(5px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}
.modal-content {
  background: #111 !important;
  padding: 30px;
  width: 90%;
  max-width: 500px;
  max-height: 92vh;
  max-height: calc(100dvh - 24px);
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  box-sizing: border-box;
  border: 4px solid #ff00ff !important;
  box-shadow: 12px 12px 0 #000, 0 0 30px rgba(255, 0, 255, 0.3) !important;
}

.modal-header {
  display: flex;
  justify-content: center;
  align-items: center;
  background: transparent;
  border-bottom: none;
  padding: 0;
  margin-bottom: 25px;
  width: 100%;
  position: relative;
}
.modal-title {
  font-family: 'Bangers', cursive;
  color: #ff00ff;
  font-size: 1.8rem;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: normal;
  -webkit-text-stroke: 1px #000;
  text-shadow: 2px 2px 0 #000;
}
.close-btn {
  position: absolute;
  right: 0;
  background: transparent;
  border: none;
  font-size: 2rem;
  color: #fff;
  cursor: pointer;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: color 0.2s;
}
.close-btn:hover {
  color: #ff00ff;
}

.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
.upload-group { margin-top: 15px; grid-column: 1 / -1; }

.modal-actions { display: flex; justify-content: flex-end; gap: 15px; margin-top: 30px; }
.cancel-btn, .save-btn {
  font-family: 'Bangers', cursive; font-size: 1.2rem; padding: 10px 20px;
  cursor: pointer; transition: transform 0.2s;
}
.cancel-btn { background: #ff3366; color: #fff; border: 3px solid #000; }
.save-btn { background: #ff00ff !important; color: #000 !important; border: 3px solid #000; }
.cancel-btn:hover, .save-btn:hover { transform: translate(-3px, -3px); }

.input-group {
    display: grid;
    margin: 0;
    min-width: 0;
}

label, .label-form {
    color: #00e5ff !important;
    font-family: 'Bangers', cursive !important;
    font-size: 1.2rem !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
    margin: 0.35em;
}

.input-form, .file-input {
    width: 100%;
    max-width: 100%;
    box-sizing: border-box;
    padding: 10px 12px !important;
    background: #000 !important;
    color: #ffffff !important;
    border: 2px solid #fff !important;
    outline: none !important;
    transition: border-color 0.2s ease;
    font-family: 'Orbitron', sans-serif !important;
}

.input-form:focus, .file-input:focus {
    border-color: #00e5ff !important;
}

@media (max-width: 640px) {
  .modal-content {
    width: 100%;
    max-width: 100%;
    padding: 16px 14px calc(18px + env(safe-area-inset-bottom, 0px));
    box-shadow: 6px 6px 0 #000, 0 0 20px rgba(255, 0, 255, 0.3) !important;
  }

  .modal-header {
    padding-right: 36px;
    margin-bottom: 18px;
    justify-content: flex-start;
    box-sizing: border-box;
  }

  .modal-title {
    font-size: 1.45rem;
  }

  .form-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .input-form,
  .file-input {
    font-size: 16px;
  }
}

@media (max-width: 480px) {
  .modal-actions {
    flex-direction: column-reverse;
    gap: 10px;
    margin-top: 20px;
  }

  .cancel-btn,
  .save-btn {
    width: 100%;
    min-height: 44px;
    box-sizing: border-box;
  }
}
</style>