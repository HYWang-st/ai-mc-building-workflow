// Independent read of a single capture, using the installed Litematica bit array.
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.HexFormat;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import fi.dy.masa.litematica.schematic.container.LitematicaBitArray;
class ReadScene {
    public static void main(String[] args)throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var root=NbtIo.readCompressed(Path.of(args[0]),NbtAccounter.create(512L<<20));
        var rs=root.getCompound("Regions").orElseThrow();
        if(rs.size()!=1 || root.getInt("MinecraftDataVersion").orElseThrow()!=Integer.getInteger("mc.dv",5023)) throw new Exception("Expected one region of the configured Minecraft version");
        var r=rs.getCompoundOrEmpty(rs.keySet().iterator().next());
        var pal=r.getList("BlockStatePalette").orElseThrow();
        boolean[] air=new boolean[pal.size()];
        for(int i=0;i<air.length;i++){
            var tag=pal.getCompound(i).orElseThrow().copy();
            tag.put("id",tag.get("Name"));tag.remove("Name");
            if(tag.contains("Properties")){
                tag.put("properties",tag.get("Properties"));tag.remove("Properties");
            }
            var state=NbtUtils.readBlockState(BuiltInRegistries.BLOCK,tag);
            if(!tag.equals(NbtUtils.writeBlockState(state))) throw new Exception("unmatched state "+i);
            air[i]=state.isAir();
        }
        int len=root.getCompoundOrEmpty("Metadata").getInt("TotalVolume").orElseThrow(), count=0;
        var indices=new LitematicaBitArray(Math.max(2,32-Integer.numberOfLeadingZeros(air.length-1)),len,r.getLongArray("BlockStates").orElseThrow());
        byte[] buf=new byte[2*len];
        for(int i=0;i<len;i++){
            int v=indices.getAt(i);
            if(!air[v])count++;
            buf[2*i]=(byte)(v>>8);buf[2*i+1]=(byte)v;
        }
        Files.writeString(Path.of(args[1]),count+" "+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(buf)));
    }
}
