import { VehicleCatalog } from "./VehicleCatalog";

export function VehicleCatalogView() {
  return (
    <div className="page compact-page">
      <div className="container">
        <h1 className="sr-only">Danh mục xe VinFast</h1>
        <VehicleCatalog />
      </div>
    </div>
  );
}
