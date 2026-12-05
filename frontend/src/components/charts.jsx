// One horizontal bar chart used everywhere, with a table view of the same numbers.
import { useI18n } from '../i18n/index.jsx'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { BLUE } from './colors.js'
import { Panel } from './ui.jsx'

export default function BarCard({
  title, note, data, labelKey, valueKey, valueName, format = (v) => v.toLocaleString('en-IN'),
  colorFor = () => BLUE, labelWidth = 120, legend,
}) {
  const { t } = useI18n()
  return (
    <Panel className="p-5">
      <h2 className="text-lg font-bold">{title}</h2>
      {note && <p className="text-sm text-muted">{note}</p>}
      {legend && (
        <div className="mt-2 flex flex-wrap gap-4 text-sm">
          {legend.map(([color, text]) => (
            <span key={text} className="flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-sm" style={{ background: color }} />{text}
            </span>
          ))}
        </div>
      )}
      <div className="mt-3" style={{ height: data.length * 32 + 40 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} layout="vertical" margin={{ left: 0, right: 16 }}>
            <CartesianGrid horizontal={false} stroke="#e2e5ec" />
            <XAxis type="number" tickFormatter={format} tick={{ fontSize: 12, fill: '#55607a' }} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey={labelKey} width={labelWidth} interval={0} tick={{ fontSize: 13, fill: '#17233f' }} tickLine={false} />
            <Tooltip formatter={(v) => [format(v), valueName]} cursor={{ fill: '#f5f6f9' }} />
            <Bar dataKey={valueKey} barSize={16} radius={[0, 4, 4, 0]} isAnimationActive={false}>
              {data.map((row) => <Cell key={row[labelKey]} fill={colorFor(row)} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-2 text-sm">
        <summary className="text-muted">{t('Show as a table')}</summary>
        <table className="mt-2 w-full">
          <tbody>
            {data.map((row) => (
              <tr key={row[labelKey]} className="border-t border-line">
                <td className="py-1">{row[labelKey]}</td>
                <td className="py-1 text-right tabular-nums">{format(row[valueKey])}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </Panel>
  )
}
