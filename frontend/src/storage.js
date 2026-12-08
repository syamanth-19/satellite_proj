/** Small JSON values kept in the browser between visits. */
export function load(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback
  } catch {
    return fallback
  }
}

export const save = (key, value) => localStorage.setItem(key, JSON.stringify(value))
