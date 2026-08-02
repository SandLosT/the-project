import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { useOnboarding } from '@/hooks/useOnboarding'
import { WizardLayout } from '@/components/wizard/WizardLayout'
import { StepBusinessProfile } from '@/components/wizard/StepBusinessProfile'
import { StepAIProfile } from '@/components/wizard/StepAIProfile'
import { StepCatalog } from '@/components/wizard/StepCatalog'
import { StepFeatureFlags } from '@/components/wizard/StepFeatureFlags'

/**
 * Validation: returns true when the current step's required fields are filled.
 * Keeps validation logic co-located with the page that knows step semantics.
 */
function isStepValid(step, data) {
  switch (step) {
    case 1:
      return (
        data.businessName.trim().length >= 2 &&
        data.slug.trim().length >= 2 &&
        data.businessCategory !== '' &&
        // national BR number: 10 (landline) or 11 (mobile) digits
        data.whatsappPhone.replace(/\D/g, '').length >= 10
      )
    case 2:
      return data.aiName.trim().length >= 1
    case 3:
      // Step is always valid — empty catalog rows are skipped on submit
      return true
    case 4:
      // No required field; user may proceed with all flags off
      return true
    default:
      return false
  }
}

export default function OnboardingPage() {
  const { tenant, loading } = useAuth()
  const navigate = useNavigate()

  const wizard = useOnboarding()
  const {
    step,
    data,
    totalSteps,
    submitting,
    submitError,
    updateField,
    updateFlag,
    addCatalogItem,
    removeCatalogItem,
    updateCatalogItem,
    nextStep,
    prevStep,
    submitOnboarding,
  } = wizard

  /**
   * Reactive guard — if the tenant state resolves (or changes) while the user
   * is already on this page, redirect them away immediately instead of letting
   * them reach the submit button.
   */
  useEffect(() => {
    if (!loading && tenant) {
      navigate('/dashboard', { replace: true })
    }
  }, [tenant, loading, navigate])

  /**
   * Absolute submit guard — even if the effect above hasn't fired yet (e.g.
   * the user clicks submit in the same render cycle that tenant appeared),
   * this inner check catches it and aborts the POST entirely.
   */
  async function handleSubmit() {
    if (tenant) {
      navigate('/dashboard', { replace: true })
      return
    }
    await submitOnboarding()
  }

  const nextDisabled = !isStepValid(step, data)

  return (
    <WizardLayout
      currentStep={step}
      totalSteps={totalSteps}
      onNext={nextStep}
      onBack={prevStep}
      onSubmit={handleSubmit}
      nextDisabled={nextDisabled}
      submitting={submitting}
    >
      {/* Per-step content */}
      {step === 1 && (
        <StepBusinessProfile data={data} updateField={updateField} />
      )}
      {step === 2 && (
        <StepAIProfile data={data} updateField={updateField} />
      )}
      {step === 3 && (
        <StepCatalog
          data={data}
          updateCatalogItem={updateCatalogItem}
          addCatalogItem={addCatalogItem}
          removeCatalogItem={removeCatalogItem}
        />
      )}
      {step === 4 && (
        <StepFeatureFlags data={data} updateFlag={updateFlag} />
      )}

      {/* Global submit error — rendered below the step content */}
      {submitError && (
        <div className="mt-6 flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-small text-red-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{submitError}</span>
        </div>
      )}
    </WizardLayout>
  )
}
