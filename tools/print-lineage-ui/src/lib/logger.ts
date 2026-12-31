const _debug = import.meta.env.VITE_LOG_LEVEL === 'debug'

export const log = {
  debug: (...args: unknown[]) => {
    if (_debug) console.debug('[debug]', ...args)
  },
  error: (...args: unknown[]) => {
    console.error('[error]', ...args)
  },
}
