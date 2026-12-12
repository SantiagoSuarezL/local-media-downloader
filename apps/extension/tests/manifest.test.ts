import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

interface Manifest {
  manifest_version: number
  permissions: string[]
  host_permissions?: string[]
  icons?: Record<string, string>
  action?: { default_icon?: Record<string, string> }
  background?: { scripts?: string[]; service_worker?: string; type?: string }
  browser_specific_settings?: {
    gecko?: {
      id?: string
      strict_min_version?: string
      data_collection_permissions?: { required?: string[] }
    }
  }
}

const manifest = JSON.parse(
  readFileSync(fileURLToPath(new URL('../src/manifest.json', import.meta.url)), 'utf8'),
) as Manifest

describe('extension manifest', () => {
  it('requests only the permissions the MVP needs', () => {
    expect(manifest.manifest_version).toBe(3)
    expect([...manifest.permissions].sort()).toEqual(['activeTab', 'storage'])
  })

  it('never asks for a host outside loopback', () => {
    // Least privilege is enforced here, not just documented: an extension that
    // can reach arbitrary hosts would hand the user's page URL to a remote
    // service the moment a URL is sent.
    expect(manifest.host_permissions).toEqual(['http://127.0.0.1/*', 'http://localhost/*'])
  })

  it('ships a toolbar icon in every declared size', () => {
    // Without icons the toolbar shows a bare "L": the extension looks
    // unfinished and is harder to pick out. Every declared path must exist in
    // public/ so Vite copies it into dist/ beside the manifest.
    const icons = manifest.icons ?? {}
    expect(Object.keys(icons).sort()).toEqual(['128', '16', '32', '48'])
    for (const [size, path] of Object.entries(icons)) {
      expect(path).toBe(`icons/icon-${size}.png`)
      expect(existsSync(fileURLToPath(new URL(`../public/${path}`, import.meta.url)))).toBe(true)
    }
    expect(manifest.action?.default_icon).toEqual(icons)
  })

  it('declares the background for both MV3 flavours (service worker + scripts)', () => {
    // Chrome MV3 only runs background.service_worker (and ignores scripts since
    // Chrome 121); Firefox only runs background.scripts as an event page and
    // does not support service workers. Declaring both is Mozilla's documented
    // cross-browser pattern. A service_worker-only manifest silently leaves
    // Firefox with no background at all (found in LibreWolf testing, v0.1.2).
    expect(manifest.background).toEqual({
      scripts: ['src/background/index.js'],
      service_worker: 'src/background/index.js',
      type: 'module',
    })
  })

  it('pins the stable Gecko identity and data declaration', () => {
    // The Gecko ID is permanent: signed updates and stored settings key off
    // it, so changing it strands every existing Firefox install.
    const gecko = manifest.browser_specific_settings?.gecko
    expect(gecko?.id).toBe('local-media-downloader@chommclitos.dev')
    // The page URL is transmitted out of the add-on to the local service, but
    // only as the explicit result of the user clicking the popup. That is
    // browsingActivity transmission, not developer collection; "none" would
    // misdescribe it. (Nested under gecko, per Mozilla's consent docs.)
    expect(gecko?.data_collection_permissions).toEqual({ required: ['browsingActivity'] })
    // Omitted on purpose: no strict_min_version keeps older Firefox versions
    // installable. Revisit only if tooling demands a floor (the combined
    // scripts+service_worker background needs Firefox >= 121 to start).
    expect(gecko?.strict_min_version).toBeUndefined()
  })
})
