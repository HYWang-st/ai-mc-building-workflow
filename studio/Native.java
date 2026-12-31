import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import fi.dy.masa.litematica.schematic.container.LitematicaBitArray;

// Offline adapter for the installed 26.3 client. Does not launch a world.
class Native {
    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var out = Path.of(args[0]);
        if (args.length == 1) {
            try (var f = Files.newBufferedWriter(out)) {
                for (var b : BuiltInRegistries.BLOCK) {
                    var n = NbtUtils.writeBlockState(b.defaultBlockState());
                    var p = n.getCompoundOrEmpty("properties");
                    f.write(n.getString("id").orElseThrow());
                    for (String k : new TreeSet<>(p.keySet()))
                        f.write("\t"+k+"="+p.getString(k).orElseThrow());
                    f.newLine();
                }
            }
            return;
        }
        var root = NbtIo.readCompressed(Path.of(args[1]), NbtAccounter.create(67108864L));
        var rs = root.getCompound("Regions").orElseThrow();
        var region = rs.getCompound(rs.keySet().iterator().next()).orElseThrow();
        var pal = region.getList("BlockStatePalette").orElseThrow();
        try (var shapes = Files.newBufferedWriter(Path.of(args[2]))) {
            for (int i=0; i<pal.size(); i++) {
                var tag = pal.getCompound(i).orElseThrow();
                tag.put("id", tag.get("Name"));
                tag.remove("Name");
                if (tag.contains("Properties")) {
                    tag.put("properties", tag.get("Properties"));
                    tag.remove("Properties");
                }
                BlockState state = NbtUtils.readBlockState(BuiltInRegistries.BLOCK, tag);
                if (!tag.equals(NbtUtils.writeBlockState(state)))
                    throw new IOException("Unknown or incomplete state: "+tag+" -> "+state);
                for (var a : state.getShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO).toAabbs())
                    shapes.write(a.minX+" "+a.minY+" "+a.minZ+" "+a.maxX+" "+a.maxY+" "+a.maxZ+" ");
                shapes.newLine();
            }
        }
        var size = region.getCompound("Size").orElseThrow();
        int count = 1;
        for (String axis : List.of("x","y","z")) count *= size.getInt(axis).orElseThrow();
        int bits = Math.max(2, 32-Integer.numberOfLeadingZeros(pal.size()-1));
        var indices = new LitematicaBitArray(bits, count, region.getLongArray("BlockStates").orElseThrow());
        try (var f = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(out)))) {
            for (int i=0; i<count; i++) f.writeInt(indices.getAt(i));
        }
    }
}
