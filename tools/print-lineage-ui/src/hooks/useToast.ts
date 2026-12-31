import { useToastContext, type ToastLevel } from '../context/ToastContext'

export function useToast(): (message: string, level?: ToastLevel) => void {
  return useToastContext().showToast
}
