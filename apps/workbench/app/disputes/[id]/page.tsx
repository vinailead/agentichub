import { CaseWorkbenchClient } from "@/components/CaseWorkbenchClient";

export default async function DisputeDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <CaseWorkbenchClient disputeId={id} />;
}
