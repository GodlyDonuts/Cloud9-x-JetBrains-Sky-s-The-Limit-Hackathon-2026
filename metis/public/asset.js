// Only the portable entry installs a provider. Keep the lab's original
// relative paths so the loopback server and its HTTP cache still work.
let resolve = (name) => name
export const asset = (name) => resolve(name)
// The common path never builds a JavaScript array of millions of
// one-character strings. Older browsers get one pre-sized byte buffer.
export function decodeBytes(encoded) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(encoded)
  const latin = atob(encoded)
  const bytes = new Uint8Array(latin.length)
  for (let i = 0; i < latin.length; i++) bytes[i] = latin.charCodeAt(i)
  return bytes
}
export function embedAssets(catalog, unpack) {
  const urls = new Map()
  resolve = (name) => {
    if (!Object.hasOwn(catalog, name)) throw Error('Missing illustration · ' + name)
    if (!urls.has(name)) {
      const [type, id] = catalog[name]
      const bytes = decodeBytes(unpack(id))
      urls.set(name, URL.createObjectURL(new Blob([bytes], { type })))
      catalog[name] = null
    }
    return urls.get(name)
  }
}
