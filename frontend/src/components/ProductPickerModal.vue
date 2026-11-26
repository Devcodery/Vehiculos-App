<template>
  <Teleport to="body">
    <Transition name="picker-fade">
      <div
        v-if="show"
        class="picker-overlay"
        :style="{ '--picker-accent': accentColor }"
        role="dialog"
        aria-modal="true"
        aria-label="Seleccionar productos del catálogo"
        @click.self="cerrar"
      >
        <div class="picker-modal cell-shaded">
          <header class="picker-header">
            <div class="picker-title-wrap">
              <h2 class="picker-title">
                <i class="fa-solid fa-boxes-stacked"></i> CATÁLOGO DE PRODUCTOS
              </h2>
              <span v-if="selectedServiceName" class="picker-subtitle">
                Servicio activo: <strong>{{ selectedServiceName }}</strong>
              </span>
            </div>
            <button
              type="button"
              class="picker-close-btn"
              aria-label="Cerrar selector"
              @click="cerrar"
            >
              <i class="fa-solid fa-xmark"></i>
            </button>
          </header>

          <div class="picker-controls">
            <div class="scope-tabs" role="tablist" aria-label="Alcance de productos">
              <button
                v-if="normalizedServiceTypeId !== null"
                type="button"
                role="tab"
                :aria-selected="scopeMode === 'service'"
                :class="['scope-tab', { active: scopeMode === 'service' }]"
                @click="scopeMode = 'service'"
              >
                <i class="fa-solid fa-wrench"></i>
                Para {{ selectedServiceName || 'este servicio' }} ({{ serviceScopeCount }})
              </button>

              <button
                type="button"
                role="tab"
                :aria-selected="scopeMode === 'all'"
                :class="['scope-tab', { active: scopeMode === 'all' }]"
                @click="scopeMode = 'all'"
              >
                <i class="fa-solid fa-layer-group"></i>
                Todos los productos ({{ allProductsCount }})
              </button>
            </div>

            <div class="filters-row" :class="{ 'filters-expanded': showMobileFilters }">
              <div class="search-row">
                <div class="search-box">
                  <i class="fa-solid fa-magnifying-glass search-icon"></i>
                  <input
                    ref="searchInputRef"
                    v-model="searchQuery"
                    type="text"
                    class="picker-input search-input"
                    placeholder="Buscar por nombre, marca, referencia, categoría o detalles..."
                    @keydown.enter.prevent
                  />
                  <button
                    v-if="searchQuery"
                    type="button"
                    class="clear-search-btn"
                    title="Limpiar búsqueda"
                    aria-label="Limpiar búsqueda"
                    @click="searchQuery = ''"
                  >
                    <i class="fa-solid fa-xmark"></i>
                  </button>
                </div>

                <button
                  type="button"
                  class="mobile-filters-toggle"
                  :class="{
                    'is-open': showMobileFilters,
                    'has-active': hasSecondaryFilters
                  }"
                  :aria-expanded="showMobileFilters"
                  aria-label="Mostrar u ocultar filtros"
                  @click="showMobileFilters = !showMobileFilters"
                >
                  <i class="fa-solid fa-sliders"></i>
                  <span>Filtros</span>
                  <span v-if="activeSecondaryFilterCount > 0" class="filters-badge">
                    {{ activeSecondaryFilterCount }}
                  </span>
                </button>
              </div>

              <div class="selects-group">
                <select
                  v-model="selectedCategory"
                  class="picker-input filter-select"
                  aria-label="Filtrar por categoría"
                >
                  <option value="TODOS">Todas las categorías</option>
                  <option v-for="cat in availableCategories" :key="cat" :value="cat">
                    {{ cat }}
                  </option>
                </select>

                <select
                  v-if="scopeMode === 'all'"
                  v-model="serviceFilter"
                  class="picker-input filter-select"
                  aria-label="Asociado a servicio"
                >
                  <option value="TODOS">Asociado a servicio: Todos</option>
                  <option value="GENERAL">Uso general</option>
                  <option
                    v-for="tipo in serviceTypes"
                    :key="tipo.tipo_revision_id"
                    :value="String(tipo.tipo_revision_id)"
                  >
                    {{ tipo.nombre }}
                  </option>
                </select>
              </div>
            </div>
          </div>

          <div class="picker-body">
            <template v-for="section in displaySections" :key="section.key">
              <section :class="{ 'outside-section': section.isOutside }">
                <header v-if="section.isOutside" class="outside-header">
                  <h3 class="outside-title">
                    <i class="fa-solid fa-compass"></i>
                    OTROS PRODUCTOS FUERA DE ESTE FILTRO ({{ section.items.length }})
                  </h3>
                  <span class="outside-hint">
                    Puedes añadir cualquier pieza aunque pertenezca a otro servicio.
                  </span>
                </header>

                <div v-if="section.items.length > 0" class="products-grid">
                  <article
                    v-for="prod in section.items"
                    :key="prod.producto_id"
                    :class="[
                      'product-card',
                      {
                        'outside-card': section.isOutside,
                        'is-selected': isSelected(prod.producto_id)
                      }
                    ]"
                  >
                    <div class="card-badges">
                      <span :class="['relation-badge', getRelationInfo(prod).badgeClass]">
                        <i :class="['fa-solid', getRelationInfo(prod).icon]"></i>
                        {{ getRelationInfo(prod).label }}
                      </span>
                      <span class="category-badge">{{ prod.categoria || 'Sin categoría' }}</span>
                    </div>

                    <div class="card-media">
                      <img
                        v-if="getProductImage(prod)"
                        :src="getProductImage(prod)"
                        :alt="prod.nombre || 'Imagen de producto'"
                        class="card-img"
                        @error="markImageFailed(prod.producto_id)"
                      />
                      <div v-else class="no-image-placeholder">
                        <i class="fa-solid fa-box-open"></i>
                        <span>SIN IMAGEN</span>
                      </div>

                      <span v-if="isSelected(prod.producto_id)" class="added-pill">
                        <i class="fa-solid fa-check"></i> AÑADIDO
                      </span>
                    </div>

                    <div class="card-info">
                      <span class="card-brand">{{ prod.marca || 'Sin marca' }}</span>
                      <h3 class="card-name" :title="prod.nombre">{{ prod.nombre }}</h3>
                      <p class="card-ref">Ref: {{ prod.referencia || 'N/A' }}</p>
                    </div>

                    <div class="card-actions">
                      <template v-if="isSelected(prod.producto_id)">
                        <div class="qty-stepper">
                          <button
                            type="button"
                            class="stepper-btn"
                            aria-label="Disminuir cantidad"
                            @click="decrementProduct(prod)"
                          >
                            -
                          </button>
                          <input
                            type="number"
                            min="1"
                            class="stepper-input"
                            aria-label="Cantidad"
                            :value="getSelectedQuantity(prod.producto_id)"
                            @input="onQuantityInput(prod.producto_id, $event)"
                            @blur="onQuantityBlur(prod.producto_id, $event)"
                          />
                          <button
                            type="button"
                            class="stepper-btn"
                            aria-label="Aumentar cantidad"
                            @click="incrementProduct(prod)"
                          >
                            +
                          </button>
                        </div>
                        <button
                          type="button"
                          class="remove-card-btn"
                          title="Quitar producto"
                          aria-label="Quitar producto"
                          @click="removeProduct(prod.producto_id)"
                        >
                          <i class="fa-solid fa-trash-can"></i>
                        </button>
                      </template>
                      <button
                        v-else
                        type="button"
                        class="add-card-btn"
                        @click="addProduct(prod)"
                      >
                        <i class="fa-solid fa-plus"></i> AÑADIR
                      </button>
                    </div>
                  </article>
                </div>

                <div v-else-if="isServiceTabActive" class="empty-state">
                  <i class="fa-solid fa-filter-circle-xmark"></i>
                  <p v-if="hasActiveFilter">
                    No hay productos de {{ selectedServiceName || 'este servicio' }} o uso general
                    que coincidan con tu búsqueda.
                  </p>
                  <p v-else>
                    No hay productos asociados a {{ selectedServiceName || 'este servicio' }} ni de
                    uso general.
                  </p>
                  <div class="empty-actions">
                    <button type="button" class="cta-btn" @click="showAllProducts">
                      <i class="fa-solid fa-layer-group"></i> MOSTRAR TODOS LOS PRODUCTOS
                    </button>
                    <button
                      v-if="hasActiveFilter"
                      type="button"
                      class="secondary-cta-btn"
                      @click="clearFilters"
                    >
                      LIMPIAR FILTROS
                    </button>
                  </div>
                </div>

                <div v-else class="empty-state">
                  <i class="fa-solid fa-ghost"></i>
                  <p v-if="products.length === 0">
                    No hay productos registrados en el catálogo todavía.
                  </p>
                  <p v-else>
                    No se encontraron productos con los filtros actuales.
                  </p>
                  <div v-if="hasAllModeFilters" class="empty-actions">
                    <button type="button" class="cta-btn" @click="clearFilters">
                      LIMPIAR FILTROS
                    </button>
                  </div>
                </div>
              </section>
            </template>

            <div
              v-if="isServiceTabActive && !hasActiveFilter && totalOutsideCount > 0"
              class="outside-banner"
            >
              <div class="outside-banner-text">
                <i class="fa-solid fa-circle-info"></i>
                <span>
                  ¿Buscas otra pieza? Hay {{ totalOutsideCount }} productos de otros servicios
                </span>
              </div>
              <button type="button" class="cta-btn" @click="scopeMode = 'all'">
                VER TODOS LOS PRODUCTOS
              </button>
            </div>
          </div>

          <footer class="picker-footer">
            <div class="footer-summary">
              <i class="fa-solid fa-cart-flatbed"></i>
              <span>
                <strong>{{ selectedProductsCount }}</strong>
                {{ selectedProductsCount === 1 ? 'producto seleccionado' : 'productos seleccionados' }}
                · <strong>{{ totalUnitsCount }}</strong> uds. totales
              </span>
            </div>
            <button type="button" class="done-btn cell-shaded" @click="cerrar">
              <i class="fa-solid fa-check"></i> LISTO
            </button>
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, nextTick, onUnmounted } from 'vue'
import { getMediaUrl } from '@/utils/media'

const STANDARD_CATEGORIES = [
  'Aceites y Fluidos',
  'Filtros',
  'Discos y Frenos',
  'Motor y Escape',
  'Suspensión y Dirección',
  'Baterías y Electricidad',
  'Neumáticos y Llantas',
  'Herramientas y Consumibles',
  'Otras Piezas'
]

const props = defineProps({
  show: { type: Boolean, default: false },
  products: { type: Array, default: () => [] },
  serviceTypes: { type: Array, default: () => [] },
  selectedServiceTypeId: { type: [Number, String], default: null },
  modelValue: { type: Array, default: () => [] },
  accentColor: { type: String, default: '#ff00ff' }
})

const emit = defineEmits(['update:modelValue', 'close'])

const scopeMode = ref('all')
const searchQuery = ref('')
const selectedCategory = ref('TODOS')
const serviceFilter = ref('TODOS')
const showMobileFilters = ref(false)
const failedImageIds = ref(new Set())
const searchInputRef = ref(null)

let savedBodyOverflow = ''
let hasLockedBodyScroll = false

const lockBodyScroll = () => {
  if (typeof document === 'undefined' || hasLockedBodyScroll) return
  savedBodyOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
  hasLockedBodyScroll = true
}

const restoreBodyScroll = () => {
  if (typeof document === 'undefined' || !hasLockedBodyScroll) return
  document.body.style.overflow = savedBodyOverflow
  hasLockedBodyScroll = false
}

const activeSecondaryFilterCount = computed(() => {
  let count = 0
  if (selectedCategory.value !== 'TODOS') count += 1
  if (serviceFilter.value !== 'TODOS') count += 1
  return count
})

const hasSecondaryFilters = computed(
  () => selectedCategory.value !== 'TODOS' || serviceFilter.value !== 'TODOS'
)

const normalizeId = (value) => {
  if (value === '' || value === null || value === undefined) return null
  const parsed = Number(value)
  return Number.isNaN(parsed) ? null : parsed
}

const normalizedServiceTypeId = computed(() => normalizeId(props.selectedServiceTypeId))

const serviceTypeNameMap = computed(() => {
  const map = new Map()
  for (const tipo of props.serviceTypes || []) {
    const id = normalizeId(tipo?.tipo_revision_id)
    if (id !== null) {
      map.set(id, tipo.nombre || `Servicio #${id}`)
    }
  }
  return map
})

const getServiceName = (tipoId) => {
  const normalized = normalizeId(tipoId)
  if (normalized === null) return null
  return serviceTypeNameMap.value.get(normalized) || `Servicio #${normalized}`
}

const selectedServiceName = computed(() => getServiceName(normalizedServiceTypeId.value))

const availableCategories = computed(() => {
  const set = new Set(STANDARD_CATEGORIES)
  for (const prod of props.products || []) {
    if (typeof prod?.categoria === 'string' && prod.categoria.trim()) {
      set.add(prod.categoria)
    }
  }
  return Array.from(set)
})

const isForCurrentService = (prod) => {
  if (normalizedServiceTypeId.value === null) return false
  return normalizeId(prod?.tipo_revision_id) === normalizedServiceTypeId.value
}

const isGeneralProduct = (prod) => normalizeId(prod?.tipo_revision_id) === null

const isInServiceScope = (prod) => isForCurrentService(prod) || isGeneralProduct(prod)

const isOutsideServiceScope = (prod) =>
  normalizedServiceTypeId.value !== null && !isInServiceScope(prod)

const getSortGroup = (prod) => {
  if (isForCurrentService(prod)) return 0
  if (isGeneralProduct(prod)) return 1
  return 2
}

const sortProducts = (list) => {
  return [...list].sort((a, b) => {
    const groupDiff = getSortGroup(a) - getSortGroup(b)
    if (groupDiff !== 0) return groupDiff

    if (getSortGroup(a) === 2) {
      const serviceA = getServiceName(a?.tipo_revision_id) || ''
      const serviceB = getServiceName(b?.tipo_revision_id) || ''
      const serviceCmp = serviceA.localeCompare(serviceB, 'es', { sensitivity: 'base' })
      if (serviceCmp !== 0) return serviceCmp
    }

    const brandCmp = (a?.marca || '').localeCompare(b?.marca || '', 'es', {
      sensitivity: 'base'
    })
    if (brandCmp !== 0) return brandCmp

    const nameCmp = (a?.nombre || '').localeCompare(b?.nombre || '', 'es', {
      sensitivity: 'base'
    })
    if (nameCmp !== 0) return nameCmp

    return Number(a?.producto_id || 0) - Number(b?.producto_id || 0)
  })
}

const matchesSearchAndCategory = (prod) => {
  if (selectedCategory.value !== 'TODOS' && prod?.categoria !== selectedCategory.value) {
    return false
  }

  const query = searchQuery.value.trim().toLowerCase()
  if (!query) return true

  const fields = [prod?.nombre, prod?.marca, prod?.referencia, prod?.categoria, prod?.detalles]
  return fields.some((field) => String(field || '').toLowerCase().includes(query))
}

const matchesServiceFilter = (prod) => {
  if (serviceFilter.value === 'TODOS') return true
  if (serviceFilter.value === 'GENERAL') return isGeneralProduct(prod)
  const targetId = normalizeId(serviceFilter.value)
  return targetId !== null && normalizeId(prod?.tipo_revision_id) === targetId
}

const serviceScopeCount = computed(() => {
  if (normalizedServiceTypeId.value === null) return 0
  return (props.products || []).filter(isInServiceScope).length
})

const allProductsCount = computed(() => (props.products || []).length)

const totalOutsideCount = computed(() => {
  if (normalizedServiceTypeId.value === null) return 0
  return (props.products || []).filter(isOutsideServiceScope).length
})

const hasActiveFilter = computed(
  () => searchQuery.value.trim().length > 0 || selectedCategory.value !== 'TODOS'
)

const hasAllModeFilters = computed(
  () => hasActiveFilter.value || serviceFilter.value !== 'TODOS'
)

const inScopeFiltered = computed(() => {
  if (normalizedServiceTypeId.value === null) return []
  return sortProducts(
    (props.products || []).filter((prod) => isInServiceScope(prod) && matchesSearchAndCategory(prod))
  )
})

const outsideFiltered = computed(() => {
  if (normalizedServiceTypeId.value === null) return []
  return sortProducts(
    (props.products || []).filter(
      (prod) => isOutsideServiceScope(prod) && matchesSearchAndCategory(prod)
    )
  )
})

const allTabFiltered = computed(() => {
  return sortProducts(
    (props.products || []).filter(
      (prod) => matchesSearchAndCategory(prod) && matchesServiceFilter(prod)
    )
  )
})

const isServiceTabActive = computed(
  () => scopeMode.value === 'service' && normalizedServiceTypeId.value !== null
)

const displaySections = computed(() => {
  const sections = [
    {
      key: 'primary',
      items: isServiceTabActive.value ? inScopeFiltered.value : allTabFiltered.value,
      isOutside: false
    }
  ]

  if (isServiceTabActive.value && hasActiveFilter.value && outsideFiltered.value.length > 0) {
    sections.push({
      key: 'outside',
      items: outsideFiltered.value,
      isOutside: true
    })
  }

  return sections
})

const getRelationInfo = (prod) => {
  if (isForCurrentService(prod)) {
    return {
      label: 'Para este servicio',
      badgeClass: 'badge-recommended',
      icon: 'fa-wrench'
    }
  }
  if (isGeneralProduct(prod)) {
    return {
      label: 'General',
      badgeClass: 'badge-general',
      icon: 'fa-globe'
    }
  }
  return {
    label: `De: ${getServiceName(prod?.tipo_revision_id) || 'Otro servicio'}`,
    badgeClass: 'badge-other-service',
    icon: 'fa-tag'
  }
}

const normalizedSelection = computed(() => {
  const entries = []
  const seen = new Set()
  for (const item of props.modelValue || []) {
    const id = normalizeId(item?.producto_id)
    if (id === null || seen.has(id)) continue
    seen.add(id)
    const rawQty = Number.parseInt(item?.cantidad, 10)
    entries.push({
      producto_id: id,
      cantidad: Number.isNaN(rawQty) || rawQty < 1 ? 1 : rawQty
    })
  }
  return entries
})

const selectionQtyMap = computed(() => {
  const map = new Map()
  for (const entry of normalizedSelection.value) {
    map.set(entry.producto_id, entry.cantidad)
  }
  return map
})

const getSelectedQuantity = (productoId) => {
  const id = normalizeId(productoId)
  if (id === null) return 0
  return selectionQtyMap.value.get(id) || 0
}

const isSelected = (productoId) => getSelectedQuantity(productoId) > 0

const selectedProductsCount = computed(() => normalizedSelection.value.length)

const totalUnitsCount = computed(() =>
  normalizedSelection.value.reduce((acc, item) => acc + item.cantidad, 0)
)

const emitSelection = (nextList) => {
  emit(
    'update:modelValue',
    nextList.map((item) => ({
      producto_id: Number(item.producto_id),
      cantidad: Math.max(1, Number.parseInt(item.cantidad, 10) || 1)
    }))
  )
}

const addProduct = (prod) => {
  const id = normalizeId(prod?.producto_id)
  if (id === null) return
  if (isSelected(id)) {
    incrementProduct(prod)
    return
  }
  emitSelection([...normalizedSelection.value, { producto_id: id, cantidad: 1 }])
}

const updateProductQuantity = (productoId, nextQty) => {
  const id = normalizeId(productoId)
  if (id === null) return
  if (nextQty < 1) {
    removeProduct(id)
    return
  }
  const nextList = normalizedSelection.value.map((item) =>
    item.producto_id === id ? { ...item, cantidad: nextQty } : { ...item }
  )
  emitSelection(nextList)
}

const incrementProduct = (prod) => {
  const id = normalizeId(prod?.producto_id)
  if (id === null) return
  const current = getSelectedQuantity(id)
  updateProductQuantity(id, current + 1)
}

const decrementProduct = (prod) => {
  const id = normalizeId(prod?.producto_id)
  if (id === null) return
  const current = getSelectedQuantity(id)
  if (current <= 1) {
    removeProduct(id)
  } else {
    updateProductQuantity(id, current - 1)
  }
}

const removeProduct = (productoId) => {
  const id = normalizeId(productoId)
  if (id === null) return
  emitSelection(normalizedSelection.value.filter((item) => item.producto_id !== id))
}

const onQuantityInput = (productoId, event) => {
  const parsed = Number.parseInt(event.target.value, 10)
  if (!Number.isNaN(parsed) && parsed >= 1) {
    updateProductQuantity(productoId, parsed)
  }
}

const onQuantityBlur = (productoId, event) => {
  const parsed = Number.parseInt(event.target.value, 10)
  const current = getSelectedQuantity(productoId) || 1
  if (Number.isNaN(parsed) || parsed < 1) {
    event.target.value = String(current)
  } else {
    updateProductQuantity(productoId, parsed)
  }
}

const getProductImage = (prod) => {
  const id = normalizeId(prod?.producto_id)
  if (id !== null && failedImageIds.value.has(id)) return null
  return getMediaUrl(prod?.imagen)
}

const markImageFailed = (productoId) => {
  const id = normalizeId(productoId)
  if (id === null || failedImageIds.value.has(id)) return
  const next = new Set(failedImageIds.value)
  next.add(id)
  failedImageIds.value = next
}

const clearFilters = () => {
  searchQuery.value = ''
  selectedCategory.value = 'TODOS'
  serviceFilter.value = 'TODOS'
}

const showAllProducts = () => {
  scopeMode.value = 'all'
  serviceFilter.value = 'TODOS'
  const anyMatchesWithCurrentFilters = (props.products || []).some(matchesSearchAndCategory)
  if (!anyMatchesWithCurrentFilters) {
    searchQuery.value = ''
    selectedCategory.value = 'TODOS'
  }
}

const cerrar = () => {
  emit('close')
}

const handleKeydown = (event) => {
  if (event.key === 'Escape' && props.show) {
    event.stopPropagation()
    cerrar()
  }
}

watch(
  () => props.show,
  (isOpen) => {
    if (isOpen) {
      scopeMode.value = normalizedServiceTypeId.value !== null ? 'service' : 'all'
      searchQuery.value = ''
      selectedCategory.value = 'TODOS'
      serviceFilter.value = 'TODOS'
      showMobileFilters.value = false
      failedImageIds.value = new Set()
      lockBodyScroll()
      if (typeof window !== 'undefined') {
        window.addEventListener('keydown', handleKeydown)
      }
      nextTick(() => {
        if (
          typeof window !== 'undefined' &&
          window.matchMedia('(pointer: fine)').matches &&
          window.innerWidth >= 768
        ) {
          searchInputRef.value?.focus()
        }
      })
    } else {
      restoreBodyScroll()
      if (typeof window !== 'undefined') {
        window.removeEventListener('keydown', handleKeydown)
      }
    }
  },
  { immediate: true }
)

watch(normalizedServiceTypeId, (nextId) => {
  if (nextId === null && scopeMode.value === 'service') {
    scopeMode.value = 'all'
  }
})

onUnmounted(() => {
  restoreBodyScroll()
  if (typeof window !== 'undefined') {
    window.removeEventListener('keydown', handleKeydown)
  }
})
</script>

<style scoped>
.picker-overlay {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100vh;
  height: 100dvh;
  background: rgba(0, 0, 0, 0.88);
  backdrop-filter: blur(5px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1300;
  padding: 12px;
  box-sizing: border-box;
}

.picker-modal {
  background: #111;
  width: 94%;
  max-width: 960px;
  max-height: 90vh;
  max-height: calc(100dvh - 24px);
  display: flex;
  flex-direction: column;
  border: 4px solid var(--picker-accent, #ff00ff);
  box-shadow:
    12px 12px 0 #000,
    0 0 32px rgba(0, 0, 0, 0.85);
  overflow: hidden;
  box-sizing: border-box;
}

.picker-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 16px 22px;
  background: #0b0c10;
  border-bottom: 3px solid var(--picker-accent, #ff00ff);
  flex-shrink: 0;
}

.picker-title-wrap {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.picker-title {
  font-family: 'Bangers', cursive;
  font-size: 1.9rem;
  color: var(--picker-accent, #ff00ff);
  margin: 0;
  letter-spacing: 1.5px;
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: normal;
  text-shadow: 2px 2px 0 #000;
}

.picker-subtitle {
  font-family: 'Roboto', sans-serif;
  font-size: 0.85rem;
  color: #bbb;
}

.picker-subtitle strong {
  color: #00e5ff;
}

.picker-close-btn {
  background: transparent;
  border: 2px solid transparent;
  color: #fff;
  font-size: 1.7rem;
  cursor: pointer;
  padding: 4px 8px;
  line-height: 1;
  transition: color 0.15s, border-color 0.15s;
}

.picker-close-btn:hover {
  color: var(--picker-accent, #ff00ff);
  border-color: var(--picker-accent, #ff00ff);
}

.picker-controls {
  padding: 14px 22px;
  background: #16181d;
  border-bottom: 2px solid #2b2b2b;
  display: flex;
  flex-direction: column;
  gap: 12px;
  flex-shrink: 0;
}

.scope-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.scope-tab {
  background: #000;
  color: #ccc;
  border: 3px solid #444;
  padding: 8px 14px;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.82rem;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  transition: transform 0.12s, border-color 0.15s, color 0.15s, background 0.15s;
}

.scope-tab:hover {
  border-color: #00e5ff;
  color: #fff;
}

.scope-tab.active {
  background: var(--picker-accent, #ff00ff);
  color: #000;
  border-color: #000;
  box-shadow: 3px 3px 0 #000;
}

.filters-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

.search-row,
.selects-group {
  display: contents;
}

.mobile-filters-toggle {
  display: none;
}

.search-box {
  position: relative;
  flex: 2 1 260px;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 12px;
  color: #00e5ff;
  font-size: 0.95rem;
  pointer-events: none;
}

.picker-input {
  background: #000;
  color: #fff;
  border: 2px solid #444;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.85rem;
  outline: none;
  box-sizing: border-box;
  transition: border-color 0.15s;
}

.picker-input:focus {
  border-color: #00e5ff;
}

.search-input {
  width: 100%;
  padding: 9px 34px 9px 36px;
}

.clear-search-btn {
  position: absolute;
  right: 8px;
  background: transparent;
  border: none;
  color: #999;
  cursor: pointer;
  padding: 4px 6px;
  font-size: 0.95rem;
}

.clear-search-btn:hover {
  color: #ff3366;
}

.filter-select {
  flex: 1 1 190px;
  padding: 9px 12px;
  cursor: pointer;
}

.picker-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior: contain;
  padding: 18px 22px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.picker-body::-webkit-scrollbar {
  width: 8px;
}

.picker-body::-webkit-scrollbar-track {
  background: #111;
}

.picker-body::-webkit-scrollbar-thumb {
  background: #444;
  border: 2px solid #111;
}

.products-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(215px, 1fr));
  gap: 16px;
}

.product-card {
  background: #171717;
  border: 3px solid #3c3c3c;
  box-shadow: 4px 4px 0 #000;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  transition: transform 0.15s, border-color 0.15s, box-shadow 0.15s;
}

.product-card:hover {
  transform: translateY(-2px);
  border-color: #00e5ff;
}

.product-card.is-selected {
  border-color: #00ff66;
  box-shadow:
    4px 4px 0 #000,
    0 0 14px rgba(0, 255, 102, 0.28);
}

.outside-card {
  border-style: dashed;
  border-color: #666;
}

.card-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.relation-badge {
  font-family: 'Orbitron', sans-serif;
  font-size: 0.65rem;
  font-weight: 700;
  padding: 3px 6px;
  border: 2px solid #000;
  text-transform: uppercase;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.badge-recommended {
  background: #ff00ff;
  color: #000;
}

.badge-general {
  background: #222;
  color: #00e5ff;
  border-color: #00e5ff;
}

.badge-other-service {
  background: #ffcc00;
  color: #000;
}

.category-badge {
  background: #0d1b22;
  color: #00e5ff;
  border: 1px solid #00e5ff;
  font-family: 'Roboto', sans-serif;
  font-size: 0.7rem;
  font-weight: 500;
  padding: 2px 6px;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-media {
  position: relative;
  height: 120px;
  width: 100%;
  background: #000;
  border: 2px solid #333;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.card-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.no-image-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: #666;
  font-family: 'Bangers', cursive;
  font-size: 1rem;
  letter-spacing: 1px;
}

.no-image-placeholder i {
  font-size: 1.9rem;
}

.added-pill {
  position: absolute;
  top: 6px;
  right: 6px;
  background: #00ff66;
  color: #000;
  border: 2px solid #000;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.65rem;
  font-weight: 700;
  padding: 2px 6px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.card-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.card-brand {
  font-family: 'Orbitron', sans-serif;
  font-size: 0.72rem;
  font-weight: 700;
  color: #00e5ff;
  text-transform: uppercase;
}

.card-name {
  margin: 0;
  font-family: 'Roboto', sans-serif;
  font-size: 0.96rem;
  font-weight: 500;
  color: #fff;
  line-height: 1.3;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 2.5em;
}

.card-ref {
  margin: 0;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.72rem;
  color: #999;
}

.card-actions {
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px dashed #333;
  display: flex;
  align-items: center;
  gap: 6px;
}

.add-card-btn {
  width: 100%;
  background: #00e5ff;
  color: #000;
  border: 2px solid #000;
  box-shadow: 2px 2px 0 #000;
  font-family: 'Bangers', cursive;
  font-size: 1.1rem;
  letter-spacing: 0.8px;
  padding: 7px 10px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  transition: transform 0.1s, background 0.15s;
}

.add-card-btn:hover {
  background: #00ff66;
  transform: translate(-1px, -1px);
}

.qty-stepper {
  display: flex;
  align-items: center;
  flex: 1;
  background: #000;
  border: 2px solid #00ff66;
  overflow: hidden;
}

.stepper-btn {
  background: #1a1a1a;
  color: #fff;
  border: none;
  width: 30px;
  height: 32px;
  font-family: 'Orbitron', sans-serif;
  font-size: 1rem;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.stepper-btn:hover {
  background: #00ff66;
  color: #000;
}

.stepper-input {
  width: 100%;
  min-width: 34px;
  background: #000;
  color: #00ff66;
  border: none;
  text-align: center;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.88rem;
  font-weight: 700;
  padding: 4px 2px;
  outline: none;
}

.remove-card-btn {
  background: #ff3366;
  color: #fff;
  border: 2px solid #000;
  height: 36px;
  width: 36px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: transform 0.1s;
}

.remove-card-btn:hover {
  transform: scale(1.05);
}

.outside-section {
  border-top: 3px dashed #ffcc00;
  padding-top: 18px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.outside-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
}

.outside-title {
  margin: 0;
  font-family: 'Bangers', cursive;
  font-size: 1.35rem;
  letter-spacing: 1px;
  color: #ffcc00;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: normal;
}

.outside-hint {
  font-family: 'Roboto', sans-serif;
  font-size: 0.82rem;
  color: #aaa;
}

.outside-banner {
  background: rgba(255, 204, 0, 0.08);
  border: 2px dashed #ffcc00;
  padding: 14px 16px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.outside-banner-text {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #ffcc00;
  font-family: 'Roboto', sans-serif;
  font-size: 0.95rem;
}

.empty-state {
  border: 3px dashed #444;
  background: #151515;
  padding: 36px 20px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
  color: #bbb;
  font-family: 'Roboto', sans-serif;
}

.empty-state i {
  font-size: 2.3rem;
  color: #666;
}

.empty-state p {
  margin: 0;
  max-width: 460px;
}

.empty-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}

.cta-btn {
  background: #ffcc00;
  color: #000;
  border: 2px solid #000;
  box-shadow: 3px 3px 0 #000;
  font-family: 'Bangers', cursive;
  font-size: 1.05rem;
  letter-spacing: 0.8px;
  padding: 8px 16px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.cta-btn:hover {
  transform: translate(-1px, -1px);
}

.secondary-cta-btn {
  background: #222;
  color: #fff;
  border: 2px solid #555;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.78rem;
  padding: 8px 14px;
  cursor: pointer;
}

.secondary-cta-btn:hover {
  border-color: #fff;
}

.picker-footer {
  padding: 14px 22px;
  background: #0b0c10;
  border-top: 3px solid #2b2b2b;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.footer-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: 'Orbitron', sans-serif;
  font-size: 0.88rem;
  color: #ccc;
}

.footer-summary i {
  color: #00ff66;
  font-size: 1.1rem;
}

.footer-summary strong {
  color: #00ff66;
}

.done-btn {
  background: #00ff66;
  color: #000;
  border: 3px solid #000;
  font-family: 'Bangers', cursive;
  font-size: 1.3rem;
  letter-spacing: 1px;
  padding: 8px 24px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  transition: transform 0.12s;
}

.done-btn:hover {
  transform: translate(-2px, -2px);
  box-shadow: 4px 4px 0 #000;
}

.picker-fade-enter-active,
.picker-fade-leave-active {
  transition: opacity 0.2s ease;
}

.picker-fade-enter-from,
.picker-fade-leave-to {
  opacity: 0;
}

@media (max-width: 640px) {
  .picker-overlay {
    padding: 0;
    align-items: stretch;
  }

  .picker-modal {
    width: 100%;
    max-width: 100%;
    height: 100vh;
    height: 100dvh;
    max-height: 100vh;
    max-height: 100dvh;
    border-left: none;
    border-right: none;
    border-bottom: none;
    box-shadow: none;
  }

  .picker-header {
    padding: 10px 12px;
  }

  .picker-title {
    font-size: 1.35rem;
    gap: 7px;
    line-height: 1.1;
  }

  .picker-subtitle {
    font-size: 0.76rem;
  }

  .picker-close-btn {
    min-width: 36px;
    min-height: 36px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .picker-controls {
    padding: 8px 12px;
    gap: 8px;
  }

  .scope-tabs {
    display: flex;
    flex-wrap: nowrap;
    gap: 6px;
  }

  .scope-tab {
    flex: 1;
    min-width: 0;
    justify-content: center;
    padding: 7px 8px;
    font-size: 0.72rem;
    line-height: 1.15;
    text-align: center;
    gap: 5px;
  }

  .scope-tab i {
    flex-shrink: 0;
  }

  .filters-row {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }

  .search-row {
    display: flex;
    align-items: stretch;
    gap: 8px;
    width: 100%;
  }

  .search-box {
    flex: 1 1 auto;
    min-width: 0;
    width: auto;
  }

  .picker-input {
    font-size: 16px;
  }

  .search-input {
    padding: 8px 32px 8px 34px;
  }

  .mobile-filters-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    flex-shrink: 0;
    background: #000;
    color: #fff;
    border: 2px solid #444;
    padding: 0 10px;
    min-height: 38px;
    font-family: 'Orbitron', sans-serif;
    font-size: 0.72rem;
    font-weight: 700;
    cursor: pointer;
  }

  .mobile-filters-toggle.is-open,
  .mobile-filters-toggle.has-active {
    border-color: #00e5ff;
    color: #00e5ff;
  }

  .filters-badge {
    background: var(--picker-accent, #ff00ff);
    color: #000;
    font-size: 0.65rem;
    font-weight: 700;
    min-width: 16px;
    height: 16px;
    padding: 0 4px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: 1px solid #000;
  }

  .selects-group {
    display: none;
    flex-direction: column;
    gap: 8px;
    width: 100%;
  }

  .filters-row.filters-expanded .selects-group {
    display: flex;
  }

  .filter-select {
    flex: 1 1 auto;
    width: 100%;
    max-width: 100%;
    min-width: 0;
    padding: 8px 10px;
  }

  .picker-body {
    padding: 10px 12px;
    gap: 14px;
  }

  .products-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .product-card {
    padding: 9px;
    gap: 7px;
    min-width: 0;
    box-shadow: 3px 3px 0 #000;
  }

  .card-media {
    height: 88px;
  }

  .card-info {
    min-width: 0;
  }

  .card-brand,
  .card-ref {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .card-name {
    font-size: 0.85rem;
    min-height: 2.3em;
  }

  .card-actions {
    gap: 4px;
    padding-top: 6px;
  }

  .add-card-btn {
    font-size: 1rem;
    padding: 7px 6px;
    min-height: 36px;
  }

  .qty-stepper {
    min-width: 0;
  }

  .stepper-btn {
    width: 26px;
    height: 32px;
    flex-shrink: 0;
  }

  .stepper-input {
    min-width: 24px;
    font-size: 16px;
    padding: 2px;
  }

  .remove-card-btn {
    width: 32px;
    height: 36px;
  }

  .outside-banner {
    padding: 10px 12px;
    gap: 8px;
  }

  .outside-banner .cta-btn {
    width: 100%;
    justify-content: center;
  }

  .picker-footer {
    padding: 10px 12px calc(10px + env(safe-area-inset-bottom, 0px));
    flex-wrap: nowrap;
    gap: 10px;
  }

  .footer-summary {
    font-size: 0.74rem;
    line-height: 1.25;
    gap: 8px;
    min-width: 0;
    flex: 1;
  }

  .done-btn {
    width: auto;
    flex-shrink: 0;
    min-height: 44px;
    padding: 8px 18px;
    font-size: 1.15rem;
    justify-content: center;
  }
}

@media (max-width: 350px) {
  .products-grid {
    grid-template-columns: 1fr;
  }
}
</style>
