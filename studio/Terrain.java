// 通用离线地形采样器：只创建临时世界并读取，不连接服务器、不写用户存档。
// 用法：java ... Terrain <seed> <x> <z> <width> <depth> [overworld|nether|end]
// 输出：surface.csv（逐列表层信息）、structures.csv（结构包围盒）
import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.*;
import net.minecraft.server.dedicated.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.notifications.NotificationManager;
import net.minecraft.server.packs.repository.*;
import net.minecraft.server.permissions.PermissionSet;
import net.minecraft.core.*;
import net.minecraft.core.registries.*;
import net.minecraft.commands.Commands;
import net.minecraft.util.datafix.DataFixers;
import net.minecraft.world.level.*;
import net.minecraft.world.level.storage.*;
import net.minecraft.world.level.levelgen.*;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.chunk.status.ChunkStatus;

class Terrain {
    public static void main(String[] args) throws Exception {
        try {
            SharedConstants.tryDetectVersion();
            Bootstrap.bootStrap();
            var access = LevelStorageSource.createDefault(Files.createTempDirectory(Path.of("."), "gen")).createAccess("sample");
            var packs = ServerPacksSource.createPackRepository(access);
            var config = new WorldLoader.InitConfig(new WorldLoader.PackConfig(packs, WorldDataConfiguration.DEFAULT, true, true), Commands.CommandSelection.DEDICATED, PermissionSet.ALL_PERMISSIONS);
            WorldStem stem = WorldLoader.load(config, ctx -> {
                var dims = WorldPresets.createNormalWorldDimensions(ctx.datapackWorldRegistries());
                var baked = dims.bake(ctx.datapackDimensions().lookupOrThrow(Registries.LEVEL_STEM));
                var settings = new LevelSettings("sample", GameType.CREATIVE, new LevelSettings.DifficultySettings(Difficulty.NORMAL, false, false), false, ctx.dataConfiguration());
                var data = new PrimaryLevelData(settings, baked.specialWorldProperty(), baked.lifecycle());
                var gen = new WorldGenSettings(new WorldOptions(Long.parseLong(args[0]), true, false), dims);
                return new WorldLoader.DataLoadOutput<>(new LevelDataAndDimensions.WorldDataAndGenSettings(data, gen), baked.dimensionsRegistryAccess());
            }, WorldStem::new, net.minecraft.util.Util.backgroundExecutor(), Runnable::run).get();
            var srv = new Local(access, packs, stem);
            srv.check(args);
            System.exit(0);
        } catch (Throwable e) {
            e.printStackTrace();
            System.exit(1);
        }
    }

    static class Local extends DedicatedServer {
        Local(LevelStorageSource.LevelStorageAccess a, PackRepository p, WorldStem s) {
            super(Thread.currentThread(), a, p, s, Optional.empty(), new DedicatedServerSettings(Path.of("local.properties")), DataFixers.getDataFixer(), new Services(null, null, null, null, null), null, new NotificationManager());
        }

        void check(String[] args) throws Exception {
            setPlayerList(new DedicatedPlayerList(this, registries(), playerDataStorage));
            createLevels();
            String dim = args.length > 5 ? args[5] : "overworld";
            ServerLevel w = switch (dim) {
                case "overworld" -> overworld();
                case "nether" -> getLevel(Level.NETHER);
                case "end" -> getLevel(Level.END);
                default -> throw new IllegalArgumentException("dimension 仅支持 overworld / nether / end: " + dim);
            };
            if (w == null) throw new IllegalStateException("无法创建维度 " + dim);
            int X = Integer.parseInt(args[1]), Z = Integer.parseInt(args[2]), W = Integer.parseInt(args[3]), D = Integer.parseInt(args[4]);
            System.out.println("Seed " + w.getSeed() + " sea " + w.getSeaLevel() + " minY " + w.getMinY() + " maxY " + w.getMaxY() + " " + X + "," + Z + " size " + W + "," + D + " dim " + dim);
            var names = new IdentityHashMap<net.minecraft.world.level.block.Block, String>();
            for (var block : BuiltInRegistries.BLOCK) names.put(block, BuiltInRegistries.BLOCK.getKey(block).toString().substring(10));
            try (var out = Files.newBufferedWriter(Path.of("surface.csv")); var str = Files.newBufferedWriter(Path.of("structures.csv"))) {
                out.write("x,z,top,cover,floor,bed,base,material,biome,wet\n");
                str.write("id,x1,y1,z1,x2,y2,z2\n");
                var pos = new BlockPos.MutableBlockPos();
                int floorY = w.getSeaLevel();
                for (int z0 = Z; z0 < Z + D; z0 += 16) {
                    for (int x0 = X; x0 < X + W; x0 += 16) {
                        var ch = w.getChunk(x0 >> 4, z0 >> 4);
                        for (var e : ch.getAllStarts().entrySet()) {
                            var st = e.getValue();
                            if (!st.isValid()) continue;
                            var bb = st.getBoundingBox();
                            str.write(registryAccess().lookupOrThrow(Registries.STRUCTURE).getKey(e.getKey()) + "," + bb.minX() + "," + bb.minY() + "," + bb.minZ() + "," + bb.maxX() + "," + bb.maxY() + "," + bb.maxZ() + "\n");
                        }
                        for (int z = z0; z < z0 + 16; z++) for (int x = x0; x < x0 + 16; x++) {
                            int t = w.getHeight(Heightmap.Types.WORLD_SURFACE, x, z) - 1;
                            if (t < w.getMinY()) t = w.getMinY() - 1;
                            int f = w.getHeight(Heightmap.Types.OCEAN_FLOOR, x, z) - 1;
                            String cover = t < w.getMinY() ? "air" : names.get(ch.getBlockState(pos.set(x, t, z)).getBlock());
                            String bed = f < w.getMinY() ? "air" : names.get(ch.getBlockState(pos.set(x, f, z)).getBlock());
                            int biomeY = Math.max(w.getMinY(), Math.min(w.getMaxY(), t));
                            String biome = w.getBiome(pos.set(x, biomeY, z)).unwrapKey().get().identifier().toString().substring(10);
                            int wet = ch.getBlockState(pos.set(x, t, z)).getFluidState().isEmpty() ? 0 : 1;
                            int base = f;
                            String mat = bed;
                            if (wet == 1 || bed.contains("coral")) {
                                for (int y = Math.min(w.getMaxY(), Math.max(floorY, f + 1)); y >= w.getMinY(); y--) {
                                    String n = names.get(ch.getBlockState(pos.set(x, y, z)).getBlock());
                                    if (y <= f && !n.contains("coral") && !n.contains("air") && !n.contains("water") && !n.contains("seagrass") && !n.contains("kelp") && !n.equals("sea_pickle") && !n.equals("lava") && !n.contains("magma")) {
                                        base = y;
                                        mat = n;
                                        break;
                                    }
                                }
                            }
                            out.write(x + "," + z + "," + t + "," + cover + "," + f + "," + bed + "," + base + "," + mat + "," + biome + "," + wet + "\n");
                        }
                    }
                    out.flush();
                    str.flush();
                    System.out.println("Rows " + (z0 + 16 - Z) + " / " + D);
                }
            }
        }
    }
}
