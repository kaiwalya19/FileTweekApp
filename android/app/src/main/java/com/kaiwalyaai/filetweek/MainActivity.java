package com.kaiwalyaai.filetweek;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.provider.DocumentsContract;
import android.provider.DocumentsContract.Document;
import android.view.View;
import android.view.WindowInsets;
import android.widget.*;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int BG=0xff101923, PANEL=0xff1b2938, TEXT=0xffeff7f8, MUTED=0xffa9bfcd, ACCENT=0xff65e2c7;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private Uri root, other;
    private LinearLayout content, results;
    private TextView folder, second, status;
    private Button pick, pickOther, duplicate, organize, compare, apply;
    private Spinner keep, group, rule;
    private List<Operation> plan=Collections.emptyList();
    private boolean busy;

    static final class FileRow {
        final Uri uri, parent; final String id, name, path, mime; final long size, time; final int flags;
        FileRow(Uri u, Uri p, String i, String n, String path, String m, long s, long t, int f) {
            uri=u; parent=p; id=i; name=n; this.path=path; mime=m; size=s; time=t; flags=f;
        }
        boolean dir(){return Document.MIME_TYPE_DIR.equals(mime);}
    }
    static final class Operation {
        final FileRow file, keeper; final String destination, digest; boolean selected=true;
        Operation(FileRow f, FileRow k, String d, String h){file=f;keeper=k;destination=d;digest=h;}
    }
    interface Task { void run() throws Exception; }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(BG); getWindow().setNavigationBarColor(BG);
        ScrollView scroll=new ScrollView(this); scroll.setBackgroundColor(BG); scroll.setFillViewport(true);
        content=new LinearLayout(this); content.setOrientation(LinearLayout.VERTICAL); content.setPadding(dp(20),dp(18),dp(20),dp(24)); scroll.addView(content);
        scroll.setOnApplyWindowInsetsListener((v,insets)->{int top=insets.getSystemWindowInsetTop(), bottom=insets.getSystemWindowInsetBottom(); v.setPadding(0,top,0,bottom);return insets.consumeSystemWindowInsets();});
        setContentView(scroll);
        TextView brand=label("KAIWALYAAI",12,ACCENT); brand.setLetterSpacing(.15f); content.addView(brand);
        TextView heading=label("FileTweek",36,TEXT); heading.setTypeface(Typeface.DEFAULT,Typeface.BOLD); content.addView(heading);
        content.addView(label("Manage files on your device, privately.",15,MUTED));
        LinearLayout folders=card("Folders"); folder=label("No folder selected",14,MUTED); folders.addView(folder); pick=button("Choose folder",folders,true,()->choose(1));
        second=label("Comparison folder: not selected",14,MUTED); folders.addView(second); pickOther=button("Choose comparison folder",folders,false,()->choose(2));
        LinearLayout dup=card("Duplicate finder"); dup.addView(label("Exact matches using SHA-256. Review the extra copies before deleting.",14,MUTED));
        keep=spinner(dup,new String[]{"Keep newest", "Keep oldest", "Keep first by path"}); duplicate=button("Find duplicates",dup,true,this::scanDuplicates);
        LinearLayout org=card("File organizer"); org.addView(label("Preview moves of files directly inside the selected folder.",14,MUTED));
        group=spinner(org,new String[]{"By file category", "By extension", "By modified month"}); organize=button("Preview organization",org,true,this::scanOrganize);
        LinearLayout cmp=card("Folder comparison"); cmp.addView(label("Compare matching relative paths in two folders. Preview only.",14,MUTED));
        rule=spinner(cmp,new String[]{"Source newer", "Source larger", "Content differs", "Missing files"}); compare=button("Compare folders",cmp,true,this::scanCompare);
        LinearLayout output=card("Review"); status=label("Choose a folder to get started.",15,MUTED); output.addView(status); results=new LinearLayout(this); results.setOrientation(LinearLayout.VERTICAL);output.addView(results);
        apply=button("Apply selected changes",output,true,this::confirm); apply.setVisibility(View.GONE); refresh();
    }
    private int dp(int n){return (int)(n*getResources().getDisplayMetrics().density+.5f);}
    private TextView label(String value,int size,int color){TextView v=new TextView(this);v.setText(value);v.setTextSize(size);v.setTextColor(color);v.setPadding(0,dp(5),0,dp(5));return v;}
    private GradientDrawable shape(int color){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(14));return d;}
    private LinearLayout card(String title){LinearLayout v=new LinearLayout(this);v.setOrientation(LinearLayout.VERTICAL);v.setBackground(shape(PANEL));v.setPadding(dp(16),dp(12),dp(16),dp(12));LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.topMargin=dp(14);content.addView(v,p);TextView h=label(title,20,TEXT);h.setTypeface(Typeface.DEFAULT,Typeface.BOLD);v.addView(h);return v;}
    private Spinner spinner(LinearLayout parent,String[] values){Spinner s=new Spinner(this);ArrayAdapter<String> adapter=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,values);adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);s.setAdapter(adapter);parent.addView(s,new LinearLayout.LayoutParams(-1,dp(48)));return s;}
    private Button button(String title,LinearLayout parent,boolean primary,Runnable run){Button b=new Button(this);b.setText(title);b.setAllCaps(false);b.setTextColor(primary?BG:TEXT);b.setBackground(shape(primary?ACCENT:0xff34495c));LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,dp(48));p.topMargin=dp(8);parent.addView(b,p);b.setOnClickListener(v->run.run());return b;}
    private void choose(int code){Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);startActivityForResult(i,code);}
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);if(result!=RESULT_OK||data==null||data.getData()==null)return; if(req==1){root=data.getData();folder.setText(DocumentsContract.getTreeDocumentId(root));}else if(req==2){other=data.getData();second.setText("Comparison: "+DocumentsContract.getTreeDocumentId(other));}clear("Folder selected. Choose a tool.");refresh();}
    private void clear(String message){plan=Collections.emptyList();results.removeAllViews();status.setText(message);apply.setVisibility(View.GONE);}
    private void refresh(){pick.setEnabled(!busy);pickOther.setEnabled(!busy);duplicate.setEnabled(!busy&&root!=null);organize.setEnabled(!busy&&root!=null);compare.setEnabled(!busy&&root!=null&&other!=null&&!root.equals(other));apply.setEnabled(!busy);keep.setEnabled(!busy);group.setEnabled(!busy);rule.setEnabled(!busy);}
    private void runTask(String message,Task task){if(busy)return;busy=true;status.setText(message);refresh();worker.execute(()->{try{task.run();}catch(Exception e){runOnUiThread(()->clear("Operation stopped: "+e.getMessage()));}finally{runOnUiThread(()->{busy=false;refresh();});}});}
    private Uri top(Uri tree){return DocumentsContract.buildDocumentUriUsingTree(tree,DocumentsContract.getTreeDocumentId(tree));}
    private static final String[] PROJECTION={Document.COLUMN_DOCUMENT_ID,Document.COLUMN_DISPLAY_NAME,Document.COLUMN_MIME_TYPE,Document.COLUMN_SIZE,Document.COLUMN_LAST_MODIFIED,Document.COLUMN_FLAGS};
    private List<FileRow> children(Uri tree,Uri parent,String prefix) throws Exception {
        Uri list=DocumentsContract.buildChildDocumentsUriUsingTree(tree,DocumentsContract.getDocumentId(parent));List<FileRow> out=new ArrayList<>();
        try(Cursor c=getContentResolver().query(list,PROJECTION,null,null,null)){
            if(c==null)throw new IllegalStateException("Folder could not be read");
            while(c.moveToNext()){String id=c.getString(0),name=c.getString(1);if(id==null||name==null)continue;out.add(new FileRow(DocumentsContract.buildDocumentUriUsingTree(tree,id),parent,id,name,prefix+name,c.getString(2),c.isNull(3)?-1:c.getLong(3),c.isNull(4)?0:c.getLong(4),c.getInt(5)));}
        }return out;
    }
    private List<FileRow> walk(Uri tree,boolean recursive) throws Exception {
        List<FileRow> pending=children(tree,top(tree),""), files=new ArrayList<>();Set<String> seen=new HashSet<>();seen.add(DocumentsContract.getTreeDocumentId(tree));
        for(int i=0;i<pending.size();i++){FileRow f=pending.get(i);if(!seen.add(f.id))continue;if(f.dir()){if(recursive)pending.addAll(children(tree,f.uri,f.path+"/"));}else if((f.flags&Document.FLAG_VIRTUAL_DOCUMENT)==0)files.add(f);}
        files.sort(Comparator.comparing(f->f.path));return files;
    }
    private String hash(Uri uri) throws Exception {
        MessageDigest digest=MessageDigest.getInstance("SHA-256");byte[] buffer=new byte[128*1024];try(InputStream in=getContentResolver().openInputStream(uri)){if(in==null)throw new IllegalStateException("Unable to open file");int count;while((count=in.read(buffer))!=-1)digest.update(buffer,0,count);}StringBuilder hex=new StringBuilder();for(byte b:digest.digest())hex.append(String.format(Locale.ROOT,"%02x",b&255));return hex.toString();
    }
    private void scanDuplicates(){clear("Scanning…");int order=keep.getSelectedItemPosition();Uri tree=root;runTask("Reading file sizes and content…",()->{
        List<FileRow> all=walk(tree,true);Map<Long,List<FileRow>> sizes=new TreeMap<>();for(FileRow f:all)sizes.computeIfAbsent(f.size,k->new ArrayList<>()).add(f);
        Map<String,List<FileRow>> hashes=new TreeMap<>();int unreadable=0;for(List<FileRow> same:sizes.values()){if(same.size()<2&&same.get(0).size>=0)continue;for(FileRow f:same){try{hashes.computeIfAbsent(hash(f.uri),k->new ArrayList<>()).add(f);}catch(Exception e){unreadable++;}}}
        List<Operation> actions=new ArrayList<>();int numGroups=0;long bytes=0;for(Map.Entry<String,List<FileRow>> entry:hashes.entrySet()){List<FileRow> matches=entry.getValue();if(matches.size()<2)continue;numGroups++;Comparator<FileRow> byPath=Comparator.comparing(f->f.path);if(order==0)matches.sort(Comparator.comparingLong((FileRow f)->f.time).reversed().thenComparing(byPath));else if(order==1)matches.sort(Comparator.comparingLong((FileRow f)->f.time==0?Long.MAX_VALUE:f.time).thenComparing(byPath));else matches.sort(byPath);FileRow original=matches.get(0);for(int j=1;j<matches.size();j++){FileRow extra=matches.get(j);Operation op=new Operation(extra,original,"",entry.getKey());op.selected=(extra.flags&Document.FLAG_SUPPORTS_DELETE)!=0;actions.add(op);bytes+=Math.max(0,extra.size);}}
        String summary=all.size()+" files • "+numGroups+" duplicate groups • "+actions.size()+" extra copies • "+format(bytes)+" potential savings"+(unreadable>0?" • "+unreadable+" unreadable files skipped":"");runOnUiThread(()->show(actions,summary,true));});}
    private static String format(long b){if(b>=1073741824L)return String.format(Locale.ROOT,"%.1f GB",b/1073741824.0);if(b>=1048576)return String.format(Locale.ROOT,"%.1f MB",b/1048576.0);if(b>=1024)return String.format(Locale.ROOT,"%.1f KB",b/1024.0);return b+" B";}
    private static String category(FileRow f,int mode){if(mode==2){if(f.time<=0)return "Unknown-date";return new java.text.SimpleDateFormat("yyyy-MM",Locale.ROOT).format(new Date(f.time));}if(mode==1){int dot=f.name.lastIndexOf('.');String e=dot>0?f.name.substring(dot+1).toLowerCase(Locale.ROOT):"";return e.matches("[a-z0-9]{1,20}")?e:"Other";}String m=f.mime==null?"":f.mime;if(m.startsWith("image/"))return "Images";if(m.startsWith("video/"))return "Videos";if(m.startsWith("audio/"))return "Audio";if(m.startsWith("text/")||m.contains("pdf")||m.contains("document")||m.contains("spreadsheet")||m.contains("presentation"))return "Documents";if(m.contains("zip")||m.contains("compressed")||m.contains("tar"))return "Archives";return "Other";}
    private void scanOrganize(){clear("Scanning…");int mode=group.getSelectedItemPosition();Uri tree=root;runTask("Preparing folder moves…",()->{List<Operation> actions=new ArrayList<>();for(FileRow f:walk(tree,false)){Operation op=new Operation(f,null,category(f,mode),null);op.selected=(f.flags&Document.FLAG_SUPPORTS_MOVE)!=0;actions.add(op);}runOnUiThread(()->show(actions,actions.size()+" candidate files. Existing names will be skipped.",false));});}
    private void scanCompare(){clear("Comparing…");Uri a=root,b=other;int mode=rule.getSelectedItemPosition();runTask("Comparing relative paths…",()->{Map<String,FileRow> target=new HashMap<>();for(FileRow f:walk(b,true))target.put(f.path,f);List<String> rows=new ArrayList<>();int total=0, errors=0;for(FileRow f:walk(a,true)){FileRow t=target.get(f.path);boolean eligible=t==null;if(t!=null){if(mode==0)eligible=f.time>0&&t.time>0&&f.time>t.time;else if(mode==1)eligible=f.size>=0&&t.size>=0&&f.size>t.size;else if(mode==2){try{eligible=!hash(f.uri).equals(hash(t.uri));}catch(Exception e){errors++;continue;}}}if(eligible){total++;if(rows.size()<500)rows.add((t==null?"MISSING  ":"MATCH  ")+f.path);}}int n=total,failed=errors;runOnUiThread(()->{clear(n+" files match the selected rule. Preview only."+(failed>0?" "+failed+" unreadable pairs skipped.":""));for(String row:rows)results.addView(label(row,14,TEXT));if(n>rows.size())results.addView(label("Showing first 500 results.",13,MUTED));});});}
    private void show(List<Operation> actions,String message,boolean deletion){plan=new ArrayList<>(actions.subList(0,Math.min(actions.size(),500)));status.setText(message+(actions.size()>500?" Showing first 500 candidates; scan again after applying.":""));results.removeAllViews();for(Operation op:plan){CheckBox item=new CheckBox(this);item.setTextColor(TEXT);item.setTextSize(14);item.setText(op.file.path+"\n"+(deletion?"Keep: "+op.keeper.path:"Move to: "+op.destination+"/")+" • "+format(Math.max(0,op.file.size)));item.setChecked(op.selected);item.setEnabled(op.selected);item.setOnCheckedChangeListener((v,checked)->op.selected=checked);results.addView(item);}apply.setText(deletion?"Delete selected duplicates":"Move selected files");apply.setVisibility(plan.stream().anyMatch(op->op.selected)?View.VISIBLE:View.GONE);}
    private void confirm(){List<Operation> selected=new ArrayList<>();for(Operation op:plan)if(op.selected)selected.add(op);if(selected.isEmpty()){status.setText("Select at least one file.");return;}boolean deletion=selected.get(0).keeper!=null;new AlertDialog.Builder(this).setTitle(deletion?"Permanently delete duplicates?":"Move selected files?").setMessage(deletion?"Delete "+selected.size()+" selected extra copies permanently. Each retained file and duplicate will be checked again before deletion. This cannot be undone by FileTweek.":"Move "+selected.size()+" files into subfolders. Existing names and unsupported provider operations are skipped.").setNegativeButton("Cancel",null).setPositiveButton(deletion?"Delete":"Move",(d,w)->execute(selected,deletion)).show();}
    private void execute(List<Operation> selected,boolean deletion){Uri tree=root;clear("Applying…");runTask("Applying selected changes…",()->{int done=0,skipped=0;List<String> issues=new ArrayList<>();Uri base=top(tree);for(Operation op:selected){try{if(deletion){if(!op.digest.equals(hash(op.keeper.uri))||!op.digest.equals(hash(op.file.uri)))throw new IllegalStateException("Content changed since preview");if(!DocumentsContract.deleteDocument(getContentResolver(),op.file.uri))throw new IllegalStateException("Provider declined deletion");}else{List<FileRow> rootFiles=children(tree,base,"");FileRow current=null,dest=null;for(FileRow f:rootFiles){if(f.id.equals(op.file.id))current=f;if(f.name.equalsIgnoreCase(op.destination))dest=f;}if(current==null||current.dir()||current.size!=op.file.size||current.time!=op.file.time||!current.name.equals(op.file.name))throw new IllegalStateException("Source changed since preview");if(dest!=null&&!dest.dir())throw new IllegalStateException("Destination name is occupied");Uri destination=dest==null?DocumentsContract.createDocument(getContentResolver(),base,Document.MIME_TYPE_DIR,op.destination):dest.uri;if(destination==null)throw new IllegalStateException("Provider declined folder creation");for(FileRow f:children(tree,destination,""))if(f.name.equalsIgnoreCase(current.name))throw new IllegalStateException("Destination name already exists");if(DocumentsContract.moveDocument(getContentResolver(),current.uri,base,destination)==null)throw new IllegalStateException("Provider declined move");}done++;}catch(Exception e){skipped++;if(issues.size()<100)issues.add(op.file.path+": "+e.getMessage());}}int count=done,failed=skipped;runOnUiThread(()->{clear(count+" completed • "+failed+" skipped or failed. Scan again to refresh.");for(String issue:issues)results.addView(label(issue,14,MUTED));});});}
    @Override protected void onDestroy(){worker.shutdown();super.onDestroy();}
}
