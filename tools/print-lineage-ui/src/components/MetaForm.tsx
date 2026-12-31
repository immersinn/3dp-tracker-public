import { NodeType, ProjectStatusOption } from '../api/client'

const FIELDS: Record<string, { key: string; label: string; type?: string }[]> = {
  Project: [
    { key: 'description', label: 'Description' },
    { key: 'status', label: 'Status' },
    { key: 'notes', label: 'Notes' },
  ],
  BuildPart: [
    { key: 'description', label: 'Description' },
    { key: 'notes', label: 'Notes' },
  ],
  PlannedBoard: [
    { key: 'notes', label: 'Notes' },
  ],
  SourceLink: [
    { key: 'url', label: 'URL' },
    { key: 'local_path', label: 'Local path' },
    { key: 'title', label: 'Title' },
    { key: 'author', label: 'Author' },
    { key: 'site', label: 'Site (Printables/Thingiverse)' },
  ],
  CADFile: [
    { key: 'format', label: 'Format (.FCStd/.step/.stl)' },
    { key: 'software', label: 'Software' },
    { key: 'notes', label: 'Notes' },
  ],
  SlicedFile: [
    { key: 'slicer', label: 'Slicer' },
    { key: 'slicer_version', label: 'Slicer version' },
    { key: 'filament_type', label: 'Filament type' },
    { key: 'filament_color', label: 'Filament color' },
    { key: 'layer_height_mm', label: 'Layer height (mm)', type: 'number' },
    { key: 'infill_pct', label: 'Infill %', type: 'number' },
  ],
  PrinterProject: [
    { key: 'description', label: 'Description' },
    { key: 'printer', label: 'Printer' },
    { key: 'notes', label: 'Notes' },
  ],
  GCodeFile: [
    { key: 'printer', label: 'Printer' },
    { key: 'filament_material', label: 'Intended material' },
    { key: 'filament_color', label: 'Intended color' },
    { key: 'layer_height_mm', label: 'Layer height (mm)', type: 'number' },
    { key: 'nozzle_size_mm', label: 'Nozzle size (mm)', type: 'number' },
    { key: 'estimated_time_s', label: 'Est. time (s)', type: 'number' },
    { key: 'filament_g', label: 'Filament (g)', type: 'number' },
    { key: 'nozzle_temp_c', label: 'Nozzle temp (°C)', type: 'number' },
    { key: 'bed_temp_c', label: 'Bed temp (°C)', type: 'number' },
  ],
  DocFile: [
    { key: 'doc_type', label: 'Type (assembly/guide/datasheet)' },
    { key: 'title', label: 'Title' },
    { key: 'notes', label: 'Notes' },
  ],
  Print: [
    { key: 'date', label: 'Date (YYYY-MM-DD)' },
    { key: 'printer', label: 'Printer' },
    { key: 'actual_time_s', label: 'Actual time (s)', type: 'number' },
    { key: 'result', label: 'Result (success/fail/partial)' },
    { key: 'notes', label: 'Notes' },
  ],
  FilamentSpool: [
    { key: 'brand', label: 'Brand' },
    { key: 'material', label: 'Material (PLA/PETG/ASA)' },
    { key: 'color', label: 'Color' },
    { key: 'color_hex', label: 'Color hex (e.g. #ff8800)' },
    { key: 'diameter_mm', label: 'Diameter (mm)', type: 'number' },
    { key: 'kg_total', label: 'Total kg', type: 'number' },
    { key: 'kg_remaining', label: 'Remaining kg', type: 'number' },
    { key: 'purchase_date', label: 'Purchase date' },
    { key: 'notes', label: 'Notes' },
  ],
}

interface Props {
  nodeType: NodeType
  meta: Record<string, unknown>
  onChange: (meta: Record<string, unknown>) => void
  statusOptions?: ProjectStatusOption[]
}

export default function MetaForm({ nodeType, meta, onChange, statusOptions }: Props) {
  const fields = FIELDS[nodeType] ?? []

  function handleChange(key: string, value: string) {
    onChange({ ...meta, [key]: value })
  }

  return (
    <div className="space-y-2">
      {fields.map((f) => {
        const isStatusSelect = f.key === 'status' && nodeType === 'Project' && statusOptions

        return (
          <div key={f.key}>
            <label className="block text-xs text-gray-600 mb-0.5">{f.label}</label>
            {isStatusSelect ? (
              <select
                value={(meta[f.key] as string) ?? ''}
                onChange={(e) => handleChange(f.key, e.target.value)}
                className="w-full border border-gray-300 rounded px-2 py-1 text-sm bg-white"
              >
                {statusOptions.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type={f.type ?? 'text'}
                value={(meta[f.key] as string) ?? ''}
                onChange={(e) => handleChange(f.key, e.target.value)}
                className="w-full border border-gray-300 rounded px-2 py-1 text-sm"
              />
            )}
          </div>
        )
      })}
    </div>
  )
}
