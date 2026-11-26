<template>
  <section class="service-products-field cell-shaded-inner" :style="{ '--field-accent': accentColor }">
    <header class="field-header">
      <div class="header-left">
        <h3 class="field-title">
          <i class="fa-solid fa-box-open"></i> {{ title }}
        </h3>
        <span class="items-counter">
          {{ selectedRows.length }} {{ selectedRows.length === 1 ? 'pieza' : 'piezas' }} ·
          {{ totalUnits }} uds.
        </span>
      </div>

      <button type="button" class="open-picker-btn cell-shaded" @click="isPickerOpen = true">
        <i class="fa-solid fa-magnifying-glass-plus"></i> Buscar / Añadir productos
      </button>
    </header>

    <p class="context-note">
      <i class="fa-solid fa-circle-info"></i>
      <span v-if="selectedServiceName">
        Al abrir el catálogo se priorizarán productos para
        <strong>{{ selectedServiceName }}</strong> y uso general, aunque puedes añadir cualquier
        producto del catálogo.
      </span>
      <span v-else>
        Puedes añadir cualquier producto del catálogo ahora o seleccionar primero un tipo de
        servicio para ver sugerencias filtradas.
      </span>
    </p>

    <div v-if="selectedRows.length > 0" class="selected-list">
      <div v-for="row in selectedRows" :key="row.producto_id" class="selected-row">
        <div class="thumb-box">
          <img
            v-if="getThumbUrl(row)"
            :src="getThumbUrl(row)"
            :alt="row.nombre"
            class="thumb-img"
            @error="markImageFailed(row.producto_id)"
          />
          <div v-else class="thumb-fallback" aria-label="Sin imagen">
            <i class="fa-solid fa-box-open"></i>
          </div>
        </div>

        <div class="row-info">
          <div class="row-top">
            <span class="row-brand">{{ row.marca }}</span>
            <span :class="['row-badge', row.badge.badgeClass]">{{ row.badge.label }}</span>
          </div>
          <div class="row-name" :title="row.nombre">{{ row.nombre }}</div>
          <div class="row-ref">Ref: {{ row.referencia || 'N/A' }}</div>
        </div>

        <div class="row-controls">
          <div class="qty-stepper">
            <button
              type="button"
              class="stepper-btn"
              :disabled="row.cantidad <= 1"
              aria-label="Disminuir cantidad"
              @click="changeQuantity(row.producto_id, row.cantidad - 1)"
            >
              -
            </button>
            <input
              type="number"
              min="1"
              class="qty-input"
              aria-label="Cantidad"
              :value="row.cantidad"
              @input="onQuantityInput(row.producto_id, $event)"
              @blur="onQuantityBlur(row.producto_id, $event)"
            />
            <button
              type="button"
              class="stepper-btn"
              aria-label="Aumentar cantidad"
              @click="changeQuantity(row.producto_id, row.cantidad + 1)"
            >
              +
            </button>
          </div>

          <button
            type="button"
            class="delete-btn"
            title="Quitar producto"
            aria-label="Quitar producto"
            @click="removeItem(row.producto_id)"
          >
            <i class="fa-solid fa-trash-can"></i>
          </button>
        </div>
      </div>
    </div>

    <div v-else class="empty-field-state">
      <p class="empty-field-text">
        No se han añadido piezas ni productos todavía.
      </p>
      <button type="button" class="empty-open-btn" @click="isPickerOpen = true">
        <i class="fa-solid fa-plus"></i> Abrir catálogo de productos
      </button>
    </div>

    <ProductPickerModal
      :show="isPickerOpen"
      :products="products"
      :service-types="serviceTypes"
      :selected-service-type-id="selectedServiceTypeId"
      :model-value="modelValue"
      :accent-color="accentColor"
      @update:model-value="handlePickerUpdate"
      @close="isPickerOpen = false"
    />
  </section>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import ProductPickerModal from '@/components/ProductPickerModal.vue'
import { getMediaUrl } from '@/utils/media'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  products: { type: Array, default: () => [] },
  serviceTypes: { type: Array, default: () => [] },
  selectedServiceTypeId: { type: [Number, String], default: null },
  title: { type: String, default: 'MATERIALES UTILIZADOS' },
  accentColor: { type: String, default: '#ff00ff' }
})

const emit = defineEmits(['update:modelValue'])

const isPickerOpen = ref(false)
const failedImageIds = ref(new Set())

const normalizeId = (value) => {
  if (value === '' || value === null || value === undefined) return null
  const parsed = Number(value)
  return Number.isNaN(parsed) ? null : parsed
}

const normalizedServiceTypeId = computed(() => normalizeId(props.selectedServiceTypeId))

const serviceTypeMap = computed(() => {
  const map = new Map()
  for (const tipo of props.serviceTypes || []) {
    const id = normalizeId(tipo?.tipo_revision_id)
    if (id !== null) {
      map.set(id, tipo.nombre || `Servicio #${id}`)
    }
  }
  return map
})

const selectedServiceName = computed(() => {
  if (normalizedServiceTypeId.value === null) return null
  return serviceTypeMap.value.get(normalizedServiceTypeId.value) || null
})

const productsById = computed(() => {
  const map = new Map()
  for (const prod of props.products || []) {
    const id = normalizeId(prod?.producto_id)
    if (id !== null) {
      map.set(id, prod)
    }
  }
  return map
})

const getRelationBadge = (prod) => {
  if (!prod) {
    return { label: 'Catálogo', badgeClass: 'badge-general' }
  }
  const prodTypeId = normalizeId(prod.tipo_revision_id)
  if (prodTypeId === null) {
    return { label: 'General', badgeClass: 'badge-general' }
  }
  if (normalizedServiceTypeId.value !== null && prodTypeId === normalizedServiceTypeId.value) {
    return { label: 'Recomendado', badgeClass: 'badge-recommended' }
  }
  const serviceName = serviceTypeMap.value.get(prodTypeId) || `Servicio #${prodTypeId}`
  return { label: `Otro servicio: ${serviceName}`, badgeClass: 'badge-other' }
}

const normalizedEntries = computed(() => {
  const result = []
  const seen = new Set()
  for (const entry of props.modelValue || []) {
    const id = normalizeId(entry?.producto_id)
    if (id === null || seen.has(id)) continue
    seen.add(id)
    const qty = Number.parseInt(entry?.cantidad, 10)
    result.push({
      producto_id: id,
      cantidad: Number.isNaN(qty) || qty < 1 ? 1 : qty
    })
  }
  return result
})

const selectedRows = computed(() => {
  return normalizedEntries.value.map((entry) => {
    const prod = productsById.value.get(entry.producto_id)
    return {
      producto_id: entry.producto_id,
      cantidad: entry.cantidad,
      marca: prod?.marca || 'Marca',
      nombre: prod?.nombre || `Producto #${entry.producto_id}`,
      referencia: prod?.referencia || null,
      imagen: prod?.imagen || null,
      badge: getRelationBadge(prod)
    }
  })
})

const totalUnits = computed(() =>
  selectedRows.value.reduce((acc, row) => acc + row.cantidad, 0)
)

const emitNextList = (nextList) => {
  emit(
    'update:modelValue',
    nextList.map((item) => ({
      producto_id: Number(item.producto_id),
      cantidad: Math.max(1, Number.parseInt(item.cantidad, 10) || 1)
    }))
  )
}

const changeQuantity = (productoId, nextQty) => {
  const safeQty = Math.max(1, Number.parseInt(nextQty, 10) || 1)
  const nextList = normalizedEntries.value.map((item) =>
    item.producto_id === productoId ? { ...item, cantidad: safeQty } : { ...item }
  )
  emitNextList(nextList)
}

const onQuantityInput = (productoId, event) => {
  const parsed = Number.parseInt(event.target.value, 10)
  if (!Number.isNaN(parsed) && parsed >= 1) {
    changeQuantity(productoId, parsed)
  }
}

const onQuantityBlur = (productoId, event) => {
  const parsed = Number.parseInt(event.target.value, 10)
  const existing = normalizedEntries.value.find((item) => item.producto_id === productoId)
  const fallback = existing ? existing.cantidad : 1
  if (Number.isNaN(parsed) || parsed < 1) {
    event.target.value = String(fallback)
  } else {
    changeQuantity(productoId, parsed)
  }
}

const removeItem = (productoId) => {
  emitNextList(normalizedEntries.value.filter((item) => item.producto_id !== productoId))
}

const handlePickerUpdate = (nextList) => {
  emitNextList(nextList)
}

const getThumbUrl = (row) => {
  if (failedImageIds.value.has(row.producto_id)) return null
  return getMediaUrl(row.imagen)
}

const markImageFailed = (productoId) => {
  if (failedImageIds.value.has(productoId)) return
  const next = new Set(failedImageIds.value)
  next.add(productoId)
  failedImageIds.value = next
}

watch(
  () => props.products,
  () => {
    failedImageIds.value = new Set()
  }
)
</script>

<style scoped>
.service-products-field {
  background: #17181d;
  border: 3px dashed #444;
  padding: 15px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  box-sizing: border-box;
  min-width: 0;
  max-width: 100%;
}

.field-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.header-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.field-title {
  margin: 0;
  color: #fff;
  font-family: 'Orbitron', sans-serif;
  font-size: 1.05rem;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.field-title i {
  color: var(--field-accent, #ff00ff);
}

.items-counter {
  background: #000;
  color: #00ff66;
  border: 2px solid #00ff66;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 3px 8px;
}

.open-picker-btn {
  background: var(--field-accent, #ff00ff);
  color: #000;
  border: 2px solid #000;
  box-shadow: 3px 3px 0 #000;
  font-family: 'Bangers', cursive;
  font-size: 1.08rem;
  letter-spacing: 0.7px;
  padding: 7px 14px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  transition: transform 0.12s;
}

.open-picker-btn:hover {
  transform: translate(-2px, -2px);
  box-shadow: 4px 4px 0 #000;
}

.context-note {
  margin: 0;
  padding: 8px 10px;
  background: rgba(0, 229, 255, 0.08);
  border-left: 3px solid #00e5ff;
  color: #bdefff;
  font-family: 'Roboto', sans-serif;
  font-size: 0.84rem;
  line-height: 1.35;
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.context-note i {
  color: #00e5ff;
  margin-top: 2px;
  flex-shrink: 0;
}

.selected-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.selected-row {
  background: #101115;
  border: 2px solid #383838;
  padding: 8px 10px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.thumb-box {
  width: 52px;
  height: 52px;
  flex-shrink: 0;
  background: #000;
  border: 2px solid #444;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.thumb-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.thumb-fallback {
  color: #666;
  font-size: 1.3rem;
}

.row-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.row-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.row-brand {
  font-family: 'Orbitron', sans-serif;
  font-size: 0.72rem;
  font-weight: 700;
  color: #00e5ff;
  text-transform: uppercase;
}

.row-badge {
  font-family: 'Roboto', sans-serif;
  font-size: 0.68rem;
  font-weight: 500;
  padding: 1px 6px;
  border: 1px solid #000;
}

.badge-recommended {
  background: #00ff66;
  color: #000;
}

.badge-general {
  background: #23272e;
  color: #bbb;
  border-color: #555;
}

.badge-other {
  background: #ffcc00;
  color: #000;
}

.row-name {
  font-family: 'Roboto', sans-serif;
  font-size: 0.94rem;
  font-weight: 500;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-ref {
  font-family: 'Orbitron', sans-serif;
  font-size: 0.7rem;
  color: #888;
}

.row-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.qty-stepper {
  display: flex;
  align-items: center;
  background: #000;
  border: 2px solid #555;
}

.stepper-btn {
  background: #1d1d1d;
  color: #fff;
  border: none;
  width: 28px;
  height: 30px;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.95rem;
  font-weight: 700;
  cursor: pointer;
}

.stepper-btn:hover:not(:disabled) {
  background: var(--field-accent, #ff00ff);
  color: #000;
}

.stepper-btn:disabled {
  color: #555;
  cursor: not-allowed;
}

.qty-input {
  width: 44px;
  background: #000;
  color: #fff;
  border: none;
  text-align: center;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.85rem;
  padding: 4px 2px;
  outline: none;
}

.delete-btn {
  background: #ff3366;
  color: #fff;
  border: 2px solid #000;
  width: 34px;
  height: 34px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.1s;
}

.delete-btn:hover {
  transform: scale(1.06);
}

.empty-field-state {
  background: #111;
  border: 2px dashed #333;
  padding: 16px 12px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.empty-field-text {
  margin: 0;
  color: #888;
  font-size: 0.9rem;
  font-style: italic;
}

.empty-open-btn {
  background: #222;
  color: #00e5ff;
  border: 2px solid #00e5ff;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.78rem;
  font-weight: 700;
  padding: 6px 12px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.empty-open-btn:hover {
  background: #00e5ff;
  color: #000;
}

@media (max-width: 640px) {
  .service-products-field {
    padding: 12px;
    gap: 10px;
  }

  .field-header {
    flex-direction: column;
    align-items: stretch;
  }

  .open-picker-btn {
    width: 100%;
    justify-content: center;
    min-height: 44px;
  }

  .row-name {
    white-space: normal;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
  }

  .row-ref {
    overflow-wrap: anywhere;
  }

  .stepper-btn {
    width: 34px;
    height: 36px;
  }

  .qty-input {
    font-size: 16px;
  }

  .delete-btn {
    width: 38px;
    height: 38px;
  }
}

@media (max-width: 560px) {
  .selected-row {
    flex-wrap: wrap;
  }

  .row-controls {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
