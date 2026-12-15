import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.util.demangler.DemanglerUtil;
import ghidra.app.util.demangler.DemangledObject;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.pcode.*;
import ghidra.program.model.symbol.Reference;
import java.nio.file.*;
import java.util.*;

public class OwnerTrace extends GhidraScript {
    private HighVariable owner;
    private JsonObject imports;
    private Long member(Varnode v, int depth) {
        if (v == null || depth > 16) return null;
        if (owner != null && v.getHigh() == owner) return 0L;
        PcodeOp def = v.getDef();
        if (def == null) return null;
        int op = def.getOpcode();
        if (op == PcodeOp.COPY || op == PcodeOp.CAST) return member(def.getInput(0), depth + 1);
        if (op == PcodeOp.PTRSUB || op == PcodeOp.INT_ADD || op == PcodeOp.PTRADD) {
            Long base = member(def.getInput(0), depth + 1);
            if (base != null && def.getInput(1).isConstant()) {
                long offset = def.getInput(1).getOffset();
                if (op == PcodeOp.PTRADD) {
                    if (!def.getInput(2).isConstant()) return null;
                    offset *= def.getInput(2).getOffset();
                }
                long result = base + offset;
                if (result >= 0 && result < 0x100000) return result;
            }
        }
        return null;
    }
    private Map<String,Object> row(Object... pairs) {
        if (pairs.length % 2 != 0) throw new IllegalArgumentException("key_value_pairs_required");
        Map<String,Object> value = new LinkedHashMap<>();
        for (int i = 0; i + 1 < pairs.length; i += 2) value.put((String)pairs[i], pairs[i+1]);
        return value;
    }
    private String signature(Address target) {
        Function f = getFunctionAt(target);
        String name = imports.has(target.toString()) ? imports.get(target.toString()).getAsString() : "";
        if (name.isEmpty()) {
            if (f == null) return "";
            name = f.getName();
        }
        try {
            DemangledObject d = DemanglerUtil.demangle(currentProgram, name);
            if (d != null) return d.getSignature(false);
        } catch (Exception ignored) { }
        return f == null ? "" : f.getPrototypeString(false, false);
    }
    @Override public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 5) throw new IllegalArgumentException("fixed_arguments_required");
        if (!args[0].equalsIgnoreCase(currentProgram.getExecutableSHA256()))
            throw new IllegalStateException("project_target_mismatch");
        imports = JsonParser.parseString(Files.readString(Path.of(args[3]))).getAsJsonObject();
        Address start = toAddr(args[1]), end = toAddr(args[2]);
        AddressSet body = new AddressSet(start, end.subtract(1));
        if (body.getNumAddresses() > 262144) throw new IllegalStateException("procedure_too_large");
        DisassembleCommand dis = new DisassembleCommand(start, body, true);
        if (!dis.applyTo(currentProgram, monitor)) throw new IllegalStateException("disassembly_failed");
        Function f = getFunctionAt(start);
        if (f == null) f = createFunction(start, null);
        if (f == null || !body.contains(f.getEntryPoint())) throw new IllegalStateException("procedure_missing");
        List<Object> calls = new ArrayList<>(), indirect = new ArrayList<>(), accesses = new ArrayList<>();
        List<Object> reads = new ArrayList<>(), predicates = new ArrayList<>(), stores = new ArrayList<>();
        DecompInterface dc = new DecompInterface();
        try {
            if (!dc.openProgram(currentProgram)) throw new IllegalStateException("decompiler_open_failed");
            DecompileResults result = dc.decompileFunction(f, 45, monitor);
            if (!result.decompileCompleted()) throw new IllegalStateException("decompile_failed");
            HighFunction high = result.getHighFunction();
            HighSymbol param = high.getLocalSymbolMap().getParamSymbol(0);
            owner = param == null ? null : param.getHighVariable();
            Iterator<PcodeOpAST> ops = high.getPcodeOps();
            int seen = 0;
            while (ops.hasNext()) {
                PcodeOpAST op = ops.next();
                if (++seen > 50000) throw new IllegalStateException("pcode_budget_exceeded");
                Address site = op.getSeqnum().getTarget();
                if (!body.contains(site)) continue;
                int code = op.getOpcode();
                if (code == PcodeOp.CALL) {
                    Address target = op.getInput(0).getAddress();
                    calls.add(row("site",site.toString(),"target",target.toString()));
                    String sig = signature(target).replace(" &", "&").replace(" *", "*");
                    if (sig.contains("su_CArchive") && (sig.contains("operator>>") || sig.contains("ReadObject"))) {
                        String primitive = "unresolved_archive_operation";
                        int width = 0;
                        if (sig.contains("double&")) { primitive = "f64"; width = 8; }
                        else if (sig.contains("float&")) { primitive = "f32"; width = 4; }
                        else if (sig.contains("__int64&")) { primitive = sig.contains("unsigned") ? "u64" : "i64"; width = 8; }
                        else if (sig.contains("long&") || sig.contains("int&")) { primitive = sig.contains("unsigned") ? "u32" : "i32"; width = 4; }
                        else if (sig.contains("short&")) { primitive = sig.contains("unsigned") ? "u16" : "i16"; width = 2; }
                        else if (sig.contains("char&")) { primitive = sig.contains("unsigned") ? "u8" : "i8"; width = 1; }
                        if (sig.contains("ReadObject") || sig.contains("**") || sig.contains("*&")) primitive = "object_reference";
                        List<Long> members = new ArrayList<>();
                        for (int n=1;n<op.getNumInputs();n++) { Long m=member(op.getInput(n),0); if(m!=null) members.add(m); }
                        reads.add(row("site",site.toString(),"primitive",primitive,"width_bytes",width,"member_candidates",members));
                    }
                } else if (code == PcodeOp.CALLIND) {
                    indirect.add(row("site",site.toString(),"status","unresolved_indirection"));
                } else if (code == PcodeOp.LOAD || code == PcodeOp.STORE) {
                    Long offset = member(op.getInput(1),0);
                    if (offset != null) {
                        int width = code == PcodeOp.LOAD ? op.getOutput().getSize() : op.getInput(2).getSize();
                        accesses.add(row("site",site.toString(),"member_offset",offset,"width_bytes",width,"access",code == PcodeOp.LOAD ? "read" : "write"));
                        if (code == PcodeOp.STORE) stores.add(row("site",site.toString(),"member_offset",offset,"width_bytes",width,"value_kind",op.getInput(2).isConstant() ? "constant" : "derived_or_copied","guard","unresolved"));
                    }
                } else if (code == PcodeOp.INT_EQUAL || code == PcodeOp.INT_NOTEQUAL || code == PcodeOp.INT_LESS || code == PcodeOp.INT_SLESS || code == PcodeOp.INT_LESSEQUAL || code == PcodeOp.INT_SLESSEQUAL) {
                    for(int n=0;n<2;n++) if(op.getInput(n).isConstant())
                        predicates.add(row("site",site.toString(),"operation",op.getMnemonic(),"constant_unsigned",Long.toUnsignedString(op.getInput(n).getOffset()),"width_bytes",op.getInput(n).getSize(),"meaning","numeric_comparison_only"));
                }
            }
        } finally { dc.dispose(); }
        List<Object> xrefs = new ArrayList<>();
        for (Reference ref : getReferencesTo(start)) xrefs.add(row("site",ref.getFromAddress().toString(),"call",ref.getReferenceType().isCall(),"data",ref.getReferenceType().isData()));
        Map<String,Object> out = row("schema",1,"provider","ghidra_direct","target_sha256",args[0],
            "start",start.toString(),"end",end.toString(),"calls",calls,"indirect",indirect,
            "member_access",accesses,"archive_reads",reads,"numeric_predicates",predicates,"stores",stores,"xrefs",xrefs,
            "unknowns",List.of("static_only","partial_project_analysis","version_source_unproven","fixup_guards_unproven"));
        Files.writeString(Path.of(args[4]),new Gson().toJson(out),StandardOpenOption.CREATE_NEW);
    }
}
