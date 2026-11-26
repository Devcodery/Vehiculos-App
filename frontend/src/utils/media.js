const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const getMediaUrl = (ruta) => {
  if (!ruta) return null
  if (ruta.startsWith('http://') || ruta.startsWith('https://')) {
    return ruta
  }
  return `${baseURL}/media/${ruta}`
}
