// Only the portable entry installs a provider. Keep the lab's original
// relative paths so the loopback server and its HTTP cache still work.
let resolve = (name) => name
export const asset = (name) => resolve(name)
export function embedAssets(catalog) {
  const urls = new Map()
  resolve = (name) => {
    if (!Object.hasOwn(catalog, name)) throw Error('Missing illustration · ' + name)
    if (!urls.has(name)) {
      const [type, encoded] = catalog[name]
      const bytes = Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0))
      urls.set(name, URL.createObjectURL(new Blob([bytes], { type })))
      catalog[name] = null
    }
    return urls.get(name)
  }
}
