import { useI18n } from '../i18n/index.jsx'
import { percent, useApi } from '../api.js'
import BarCard from '../components/charts.jsx'
import { Figures, PageTitle, Panel, Status } from '../components/ui.jsx'

const ROWS = [
  ['accuracy', 'Accuracy'], ['precision', 'Precision'], ['recall', 'Recall'], ['f1', 'F1'],
  ['roc_auc', 'ROC-AUC'], ['cv_roc_auc_mean', '5-fold CV ROC-AUC'], ['train_roc_auc', 'Train ROC-AUC'],
  ['brier_score', 'Brier score (lower is better)'],
]
const NAMES = { xgboost: 'XGBoost (used)', random_forest: 'Random Forest (baseline)' }

export default function Model() {
  const { t } = useI18n()
  const { data, error } = useApi('/model')
  if (!data) return <><PageTitle title={t('Model report')} /><Status error={error} loading={!error} /></>
  const models = Object.entries(data.models)
  const main = data.models[data.main_model]

  return (
    <>
      <PageTitle title={t('Model report')}>{t('How well the app predicts whether a registered donor will go ahead.')}</PageTitle>
      <p className="mb-4 rounded-md border-l-4 border-miss bg-orange-50 p-4">
        {t('Synthetic data. Not evidence of real-world performance. These scores show the model recovering the rule used to generate the data.')}
      </p>
      <Figures items={[
        [t('ROC-AUC on test donors'), main.roc_auc.toFixed(3)],
        [t('Accuracy'), percent(main.accuracy), t('Always guessing: {value}', { value: percent(data.majority_class_accuracy) })],
        [t('Training donors'), data.n_train.toLocaleString('en-IN')],
        [t('Test donors'), data.n_test.toLocaleString('en-IN'), t('Stratified 80/20 split')],
      ]} />

      <div className="mt-4">
        <BarCard title={t('What influences the prediction most')}
          note={t('SHAP global importance (average effect, log-odds). Shows influence on the model, not cause.')}
          data={data.shap_global_importance.map((row) => ({ ...row, label: t(row.label) }))} labelKey="label" valueKey="mean_abs_shap" valueName={t('Mean |SHAP|')}
          format={(v) => v.toFixed(2)} labelWidth={170} />
      </div>

      <div className="mt-4 grid items-start gap-4 lg:grid-cols-2">
        <Panel className="overflow-x-auto p-5">
          <h2 className="text-lg font-bold">{t('Compared with the baseline')}</h2>
          <table className="mt-2 w-full">
            <thead>
              <tr className="text-left text-sm text-muted">
                <th>{t('Metric')}</th>{models.map(([k]) => <th key={k} className="text-right">{t(NAMES[k])}</th>)}
              </tr>
            </thead>
            <tbody>
              {ROWS.map(([key, label]) => (
                <tr key={key} className="border-t border-line">
                  <td className="py-2">{t(label)}</td>
                  {models.map(([k, m]) => <td key={k} className="py-2 text-right tabular-nums">{m[key].toFixed(3)}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-sm text-muted">{t('The two models perform about the same on this data.')}</p>
        </Panel>
        <div className="space-y-4">
          {models.map(([key, m]) => <Confusion key={key} name={t(NAMES[key])} c={m.confusion_matrix} />)}
        </div>
      </div>
    </>
  )
}

function Confusion({ name, c }) {
  const { t } = useI18n()
  const cell = (value, correct) => (
    <td className={`rounded p-3 text-center font-bold ${correct ? 'bg-action-soft' : 'bg-canvas'}`}>{value}</td>
  )
  return (
    <Panel className="p-5">
      <h2 className="font-bold">{t('Confusion matrix, {name}', { name })}</h2>
      <table className="mt-2 w-full border-separate border-spacing-1">
        <thead className="text-sm text-muted">
          <tr><th /><th>{t("Predicted: won't")}</th><th>{t('Predicted: will')}</th></tr>
        </thead>
        <tbody>
          <tr><th className="text-left text-sm text-muted">{t("Actually won't")}</th>{cell(c.true_negative, true)}{cell(c.false_positive)}</tr>
          <tr><th className="text-left text-sm text-muted">{t('Actually will')}</th>{cell(c.false_negative)}{cell(c.true_positive, true)}</tr>
        </tbody>
      </table>
    </Panel>
  )
}
