// Adapted from the workspace ReadCity.java for multi-region overlays with an exact allowance for air.
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.*;
import fi.dy.masa.litematica.schematic.container.LitematicaBitArray;
import fi.dy.masa.litematica.schematic.LitematicaSchematic;
import fi.dy.masa.litematica.schematic.placement.*;

class ReadSparse {
    static int n(CompoundTag t,String key){return t.getInt(key).orElseThrow();}
    static void test(boolean ok,Object message)throws Exception{
        if(!ok)throw new IOException(message.toString());
    }
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var regs=RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY);
        var path=Path.of(args[0]);
        var root=NbtIo.readCompressed(path,NbtAccounter.create(268435456L));
        test(n(root,"Version")==7 && n(root,"SubVersion")==1 && n(root,"MinecraftDataVersion")==Integer.getInteger("mc.dv",5023),"version");
        var rs=root.getCompound("Regions").orElseThrow();
        int count=0, clears=0, expectedClears=args.length>1?Integer.parseInt(args[1]):0;
        try(var out=Files.newBufferedWriter(Path.of("readback.tsv"))){
            for(String key:rs.keySet()){
                var r=rs.getCompoundOrEmpty(key);
                var pal=r.getList("BlockStatePalette").orElseThrow();
                var states=new BlockState[pal.size()];
                for(int i=0;i<pal.size();i++){
                    var tag=pal.getCompound(i).orElseThrow().copy();
                    tag.put("id",tag.get("Name"));tag.remove("Name");
                    if(tag.contains("Properties")){
                        tag.put("properties",tag.get("Properties"));tag.remove("Properties");
                    }
                    states[i]=NbtUtils.readBlockState(BuiltInRegistries.BLOCK,tag);
                    test(tag.equals(NbtUtils.writeBlockState(states[i])),tag+" -> "+states[i]);
                }
                var size=r.getCompoundOrEmpty("Size");
                int w=n(size,"x"),h=n(size,"y"),d=n(size,"z"),len=w*h*d;
                int bits=Math.max(2,32-Integer.numberOfLeadingZeros(pal.size()-1));
                var indices=new LitematicaBitArray(bits,len,r.getLongArray("BlockStates").orElseThrow());
                byte[] buf=new byte[2*len];
                for(int i=0;i<len;i++){
                    int v=indices.getAt(i);
                    test(v>=0 && v<pal.size() && (v==0)==states[v].isAir(),"index "+i);
                    if(v==0)clears++;
                    buf[2*i]=(byte)(v>>8);buf[2*i+1]=(byte)v;
                }
                count+=len;
                out.write(key+"\t"+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(buf))+"\n");
                test(r.getList("TileEntities").orElseThrow().isEmpty(),key);
            }
        }
        test(count==n(root.getCompoundOrEmpty("Metadata"),"TotalVolume"),"totals");
        test(clears==expectedClears && count-clears==n(root.getCompoundOrEmpty("Metadata"),"TotalBlocks"),"air/non-air totals");
        System.out.println("MC state check OK "+count+" cells "+rs.size()+" regions");
        // Offline client directory stub in this disposable JVM. No game launch or level.
        var mc=net.minecraft.client.Minecraft.class;
        var unsafe=Class.forName("sun.misc.Unsafe");
        var field=unsafe.getDeclaredField("theUnsafe");field.setAccessible(true);
        var client=unsafe.getMethod("allocateInstance",Class.class).invoke(field.get(null),mc);
        var directory=mc.getDeclaredField("gameDirectory");directory.setAccessible(true);
        directory.set(client,path.getParent().toFile());
        var singleton=mc.getDeclaredField("instance");singleton.setAccessible(true);
        singleton.set(null,client);
        fi.dy.masa.litematica.world.SchematicWorldHandler.INSTANCE.setDynamicRegistryManager(regs);
        var loaded=LitematicaSchematic.createFromFile(path.getParent(),path.getFileName().toString());
        test(loaded!=null && loaded.getSubRegionCount()==rs.size(),"file load");
        for(String key:rs.keySet()){
            var r=rs.getCompoundOrEmpty(key);
            var palette=r.getList("BlockStatePalette").orElseThrow();
            var box=loaded.getSubRegionContainer(key);
            test(box!=null && loaded.getBlockEntityMapForRegion(key).size()==r.getList("TileEntities").orElseThrow().size(),key);
            var states=new BlockState[palette.size()];
            for(int i=0;i<states.length;i++){
                var tag=palette.getCompound(i).orElseThrow();
                tag.put("id",tag.get("Name"));
                if(tag.contains("Properties"))tag.put("properties",tag.get("Properties"));
                states[i]=NbtUtils.readBlockState(BuiltInRegistries.BLOCK,tag);
            }
            var origin=r.getCompoundOrEmpty("Position");
            test(loaded.getSubRegionPosition(key).equals(new BlockPos(n(origin,"x"),n(origin,"y"),n(origin,"z"))),key);
            var dim=box.getSize();
            var size=r.getCompoundOrEmpty("Size");
            test(dim.getX()==n(size,"x") && dim.getY()==n(size,"y") && dim.getZ()==n(size,"z"),key);
            int w=dim.getX(),h=dim.getY(),d=dim.getZ();
            var a=new LitematicaBitArray(Math.max(2,32-Integer.numberOfLeadingZeros(states.length-1)),w*h*d,r.getLongArray("BlockStates").orElseThrow());
            for(int y=0;y<h;y++)for(int z=0;z<d;z++)for(int x=0;x<w;x++)
                if(box.get(x,y,z)!=states[a.getAt((y*d+z)*w+x)])throw new IOException("Container mismatch "+key);
        }
        if(args.length==5){
            var anchor=new BlockPos(Integer.parseInt(args[2]),Integer.parseInt(args[3]),Integer.parseInt(args[4]));
            var placement=SchematicPlacement.createTemporary(loaded,anchor);
            var boxes=placement.getSubRegionBoxes(SubRegionPlacement.RequiredEnabled.PLACEMENT_ENABLED);
            test(placement.getOrigin().equals(anchor) && boxes.size()==rs.size(),"placement");
            for(String key:rs.keySet()){
                var r=rs.getCompoundOrEmpty(key);
                var p=r.getCompoundOrEmpty("Position");
                var s=r.getCompoundOrEmpty("Size");
                var lo=anchor.offset(n(p,"x"),n(p,"y"),n(p,"z"));
                var hi=lo.offset(n(s,"x")-1,n(s,"y")-1,n(s,"z")-1);
                var box=boxes.get(key);
                test(box.getPos1().equals(lo) && box.getPos2().equals(hi),"placement "+key);
            }
            System.out.println("Litematica placement boxes OK "+boxes.size()+" at "+anchor);
        }
        System.out.println("Litematica file load OK");
    }
}
