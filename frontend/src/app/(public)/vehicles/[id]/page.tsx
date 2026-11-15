import { VehicleDetailView } from "@/features/vehicles/VehicleDetailView";
import { notFound } from "next/navigation";
import { ApiRequestError, catalogApi } from "@/services/proposed-api";

export default async function VehicleDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    const vehicle = await catalogApi.vehicle(id);
    return <VehicleDetailView key={id} vehicleId={id} initialVehicle={vehicle} />;
  } catch (cause) {
    if (cause instanceof ApiRequestError && cause.status === 404) notFound();
    // A temporary API failure does not establish that the vehicle is missing.
    return <VehicleDetailView key={id} vehicleId={id} />;
  }
}
