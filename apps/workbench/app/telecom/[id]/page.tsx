import { TelecomDossierClient } from "@/components/TelecomDossierClient";

export default async function TelecomDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <TelecomDossierClient interactionId={id} />;
}
