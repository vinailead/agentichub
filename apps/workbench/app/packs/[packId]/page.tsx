import { GenericPackWorkbenchClient } from "@/components/GenericPackWorkbenchClient";

export default async function PackWorkbenchPage({
  params,
}: {
  params: Promise<{ packId: string }>;
}) {
  const { packId } = await params;
  return <GenericPackWorkbenchClient packId={packId} />;
}
