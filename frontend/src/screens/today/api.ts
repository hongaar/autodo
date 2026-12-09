import { client } from "../../app/api";
import { type Endpoints, endpoints } from "./contract";

export const api = client<Endpoints>(endpoints);
