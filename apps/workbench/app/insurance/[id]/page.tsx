import { InsuranceDossierClient } from "@/components/InsuranceDossierClient";

export default async function InsuranceClaimPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <InsuranceDossierClient claimId={id} />;
}
