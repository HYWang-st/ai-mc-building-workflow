// Flat terrain: one lit ground plane under the models. No world data is baked in.
function terrainInit(){
 const plane=new T.Mesh(new T.BoxGeometry(2048,1,2048),new T.MeshStandardMaterial({color:0x91ab9c}));
 plane.position.y=-.5;plane.receiveShadow=true;scene.add(plane)
}
