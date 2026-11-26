<template>
  <div class="modal-overlay" @click.self="cerrar">
    <div class="modal-content cell-shaded">
        
        <header class="modal-header">
          <h2 class="modal-title"><i class="fa-solid fa-wrench"></i> REGISTRAR SERVICIO</h2>
          <button type="button" @click="cerrar" class="close-btn"><i class="fa-solid fa-xmark"></i></button>
        </header>
        
        <form @submit.prevent="saveService" class="comic-form">
          <div class="modal-scroll-body">
            <div class="form-grid">
              <div class="input-group">
                <label for="vehiculo" class="label-form">Vehículo:</label>
                <select id="vehiculo" v-model="serviceForm.vehiculo_id" class="input-form select-form" required>
                  <option value="" disabled>Selecciona un coche...</option>
                  <option v-for="car in vehiculos" :key="car.matricula" :value="car.matricula">
                    {{ car.matricula }} - {{ car.alias || car.modelo }}
                  </option>
                </select>
              </div>

              <div class="input-group">
                <label for="tipo_revision" class="label-form">Tipo de Servicio:</label>
                <select id="tipo_revision" v-model="serviceForm.tipo_revision_id" class="input-form select-form" required>
                  <option value="" disabled>Selecciona el tipo...</option>
                  <option v-for="tipo in tiposRevision" :key="tipo.tipo_revision_id" :value="tipo.tipo_revision_id">
                    {{ tipo.nombre }}
                  </option>
                </select>
              </div>

              <div class="input-group">
                <label for="km_servicio" class="label-form">Kilometraje Actual:</label>
                <input id="km_servicio" v-model="serviceForm.kilometro_servicio" type="number" class="input-form" required min="0" placeholder="Ej: 45000">
              </div>

              <div class="input-group">
                <label for="precio_servicio" class="label-form">Precio Total (€):</label>
                <input id="precio_servicio" v-model="serviceForm.precio" type="number" step="0.01" class="input-form" min="0" placeholder="Ej: 150.50">
              </div>

              <div class="input-group" style="grid-column: 1 / -1;">
                <label for="notas_servicio" class="label-form">Notas:</label>
                <textarea id="notas_servicio" v-model="serviceForm.nota" rows="2" class="input-form" placeholder="Ej: Se observa desgaste en la correa, revisar en la próxima..."></textarea>
              </div>
            </div>

            <ServiceProductsField
              v-model="selectedProducts"
              :products="catalogoProductos"
              :service-types="tiposRevision"
              :selected-service-type-id="serviceForm.tipo_revision_id"
              title="MATERIALES UTILIZADOS"
              accent-color="#ff00ff"
            />
          </div>

          <div class="modal-actions">
            <button type="button" class="cancel-btn cell-shaded" @click="cerrar">
              CANCELAR
            </button>
            <button type="submit" class="save-btn cell-shaded">
              <i class="fa-solid fa-floppy-disk"></i> REGISTRAR SERVICIO
            </button>
          </div>
        </form>

    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/services/api'
import { useNotificationStore } from '@/stores/notification'
import ServiceProductsField from '@/components/ServiceProductsField.vue'

const emit = defineEmits(['close', 'refreshServices'])
const notificationStore = useNotificationStore()

const vehiculos = ref([])
const tiposRevision = ref([])
const catalogoProductos = ref([])

const serviceForm = ref({
  vehiculo_id: '',
  tipo_revision_id: '',
  kilometro_servicio: 0,
  precio: null,
  nota: ''
})

const selectedProducts = ref([])

const cerrar = () => {
  emit('close')
}

const fetchDropdownData = async () => {
  try {
    const [vehiculosRes, tiposRes, productosRes] = await Promise.all([
      api.get('/vehiculos/'),
      api.get('/revisiones/tipos/'),
      api.get('/productos/')
    ])
    
    vehiculos.value = vehiculosRes.data
    tiposRevision.value = tiposRes.data
    catalogoProductos.value = productosRes.data
  } catch (error) {
    console.error("Error cargando catálogos:", error)
  }
}

onMounted(() => {
  fetchDropdownData()
})

const saveService = async () => {
  try {
    const payload = {
      vehiculo_id: serviceForm.value.vehiculo_id,
      tipo_revision_id: parseInt(serviceForm.value.tipo_revision_id, 10),
      kilometro_servicio: serviceForm.value.kilometro_servicio,
      precio: serviceForm.value.precio || 0,
      nota: serviceForm.value.nota || "",
      productos_utilizados: selectedProducts.value
        .filter(p => p && p.producto_id && !Number.isNaN(parseInt(p.producto_id, 10)))
        .map(p => ({
          producto_id: parseInt(p.producto_id, 10),
          cantidad: Math.max(1, parseInt(p.cantidad, 10) || 1)
        }))
    }

    await api.post('/revisiones/', payload)
    
    notificationStore.showSuccess("¡Servicio registrado con éxito!")
    emit('refreshServices')
    cerrar()

  } catch (error) {
    console.error("Error al registrar servicio:", error)
    notificationStore.showError("Hubo un error al registrar el servicio. Revisa la consola.")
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
  padding: 22px 24px;
  width: 90%;
  max-width: 680px;
  border: 4px solid #ff00ff !important;
  box-shadow: 12px 12px 0 #000, 0 0 30px rgba(255, 0, 255, 0.3) !important;
  display: flex;
  flex-direction: column;
  max-height: 92vh;
  max-height: calc(100dvh - 24px);
  overflow: hidden;
  box-sizing: border-box;
}

.modal-header {
  display: flex;
  justify-content: center;
  align-items: center;
  background: transparent;
  border-bottom: none;
  padding: 0;
  margin-bottom: 20px;
  width: 100%;
  position: relative;
  flex-shrink: 0;
  box-sizing: border-box;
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
  min-width: 36px;
  min-height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: color 0.2s;
}
.close-btn:hover {
  color: #ff00ff;
}

.comic-form {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.modal-scroll-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior: contain;
  padding-right: 4px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
  margin-bottom: 20px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 15px;
  flex-shrink: 0;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 2px dashed #333;
}
.cancel-btn, .save-btn {
  font-family: 'Bangers', cursive;
  font-size: 1.2rem;
  padding: 10px 20px;
  cursor: pointer;
  transition: transform 0.2s;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.cancel-btn { background: #ff3366; color: #fff; border: 3px solid #000; }
.save-btn { background: var(--neon-pink); color: #000; border: 3px solid #000; }
.cancel-btn:hover, .save-btn:hover { transform: translate(-3px, -3px); }


.input-group {
  display: flex;
  flex-direction: column;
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
.input-form {
    width: 100% !important;
    max-width: 100% !important;
    min-width: 0 !important;
    box-sizing: border-box !important;
    padding: 10px 12px !important;
    background: #000 !important;
    color: #ffffff !important;
    border: 2px solid #fff !important;
    outline: none !important;
    transition: border-color 0.2s ease;
    font-family: 'Orbitron', sans-serif !important;
}
.input-form:focus { border-color: #00e5ff !important; }
textarea.input-form { resize: vertical; box-sizing: border-box; font-family: 'Orbitron', sans-serif !important; }
.select-form { cursor: pointer; }


input[type="number"]::-webkit-outer-spin-button,
input[type="number"]::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
input[type="number"] { -moz-appearance: textfield; appearance: textfield; }

@media (max-width: 640px) {
  .modal-overlay {
    padding: 0;
    align-items: stretch;
  }

  .modal-content {
    width: 100%;
    max-width: 100%;
    height: 100vh;
    height: 100dvh;
    max-height: 100vh;
    max-height: 100dvh;
    padding: 14px 14px calc(12px + env(safe-area-inset-bottom, 0px));
    border-left: none;
    border-right: none;
    border-bottom: none;
    box-shadow: none !important;
  }

  .modal-header {
    margin-bottom: 12px;
    padding-right: 36px;
    justify-content: flex-start;
  }

  .modal-title {
    font-size: 1.45rem;
  }

  .modal-scroll-body {
    padding-right: 0;
  }

  .form-grid {
    grid-template-columns: 1fr;
    gap: 10px;
    margin-bottom: 14px;
  }

  .input-form {
    font-size: 16px !important;
    padding: 10px !important;
  }

  .modal-actions {
    flex-direction: row;
    gap: 10px;
    margin-top: 10px;
    padding-top: 10px;
  }

  .cancel-btn,
  .save-btn {
    flex: 1;
    min-height: 46px;
    font-size: 1.1rem;
    padding: 10px 12px;
    gap: 6px;
    text-align: center;
    line-height: 1.15;
  }
}
</style>