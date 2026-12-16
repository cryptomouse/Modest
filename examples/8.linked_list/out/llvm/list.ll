target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: list

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'list' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'list' --
; -- strings --
@.str1 = private constant [14 x i8] [i8 110, i8 111, i8 100, i8 101, i8 95, i8 103, i8 101, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str2 = private constant [17 x i8] [i8 110, i8 111, i8 100, i8 101, i8 95, i8 105, i8 110, i8 115, i8 101, i8 114, i8 116, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
; -- endstrings --
%list_Node = type {
	ptr,
	ptr,
	ptr
}

%list_List = type {
	ptr,
	ptr,
	%Nat32
}

define ptr @list_create() {
	%list = call ptr @malloc(%SizeT 24)
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %list, i8 0, %Nat32 24, i1 0)
	ret ptr %list
}

define %Nat32 @list_size_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret %Nat32 0
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%6 = load %Nat32, ptr %5
	ret %Nat32 %6
}

define ptr @list_first_node_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_last_node_get(ptr %list) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_node_first(ptr %list, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr null
5:
	br label %6
6:
	; endif_0
	%7 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	store ptr %new_node, ptr %7
	%8 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	store ptr %new_node, ptr %8
	%9 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%10 = load %Nat32, ptr %9
	%11 = add %Nat32 %10, 1
	store %Nat32 %11, ptr %9
	ret ptr %new_node
}

define ptr @list_node_create() {
	%node = call ptr @malloc(%SizeT 24)
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %node, i8 0, %Nat32 24, i1 0)
	ret ptr %node
}

define ptr @list_node_next_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 0
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_node_prev_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 1
	%6 = load ptr, ptr %5
	ret ptr %6
}

define ptr @list_node_data_get(ptr %node) {
; if_0
	%1 = icmp eq ptr %node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %node, %Int32 0, %Int32 2
	%6 = load ptr, ptr %5
	ret ptr %6
}

define void @list_node_insert_right(ptr %left, ptr %new_right) {
	;printf("node_insert_right\n")
	%1 = getelementptr %list_Node, ptr %left, %Int32 0, %Int32 0
	%old_right = load ptr, ptr %1
	%2 = getelementptr %list_Node, ptr %left, %Int32 0, %Int32 0
	store ptr %new_right, ptr %2
; if_0
	%3 = icmp ne ptr %old_right, null
	br %Bool %3, label %4, label %6
4:
	; then_0
	%5 = getelementptr %list_Node, ptr %old_right, %Int32 0, %Int32 1
	store ptr %new_right, ptr %5
	br label %6
6:
	; endif_0
	%7 = getelementptr %list_Node, ptr %new_right, %Int32 0, %Int32 0
	store ptr %old_right, ptr %7
	%8 = getelementptr %list_Node, ptr %new_right, %Int32 0, %Int32 1
	store ptr %left, ptr %8
	ret void
}

define ptr @list_node_get(ptr %list, %Int32 %pos) {
	%node = alloca ptr, align 8
	%i = alloca %Nat32, align 4
	%i.2 = alloca %Nat32, align 4
; if_0
	%1 = icmp eq ptr %list, null
	%2 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%3 = load %Nat32, ptr %2
	%4 = icmp eq %Nat32 %3, 0
	%5 = or %Bool %1, %4
	br %Bool %5, label %6, label %8
6:
	; then_0
	ret ptr null
7:
	br label %8
8:
	; endif_0
	%9 = call %Int (ptr, ...) @printf(ptr @.str1, %Int32 %pos)
	store ptr null, ptr %node
; if_1
	%10 = icmp sge %Int32 %pos, 0
	br %Bool %10, label %11, label %33
11:
	; then_1
	%12 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	%13 = load ptr, ptr %12
	store ptr %13, ptr %node
	%14 = icmp slt %Int32 %pos, 0
	%15 = sub %Int32 0, %pos
	%16 = select %Bool %14, %Int32 %15, %Int32 %pos
	%n = bitcast %Int32 %16 to %Nat32
; if_2
	%17 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%18 = load %Nat32, ptr %17
	%19 = icmp ugt %Nat32 %n, %18
	br %Bool %19, label %20, label %22
20:
	; then_2
	ret ptr null
21:
	br label %22
22:
	; endif_2
	store %Nat32 0, ptr %i
; while_1
	br label %23
23:
	; again_1
	%24 = load %Nat32, ptr %i
	%25 = icmp ult %Nat32 %24, %n
	br %Bool %25, label %26, label %32
26:
	; body_1
	%27 = load ptr, ptr %node
	%28 = getelementptr %list_Node, ptr %27, %Int32 0, %Int32 0
	%29 = load ptr, ptr %28
	store ptr %29, ptr %node
	%30 = load %Nat32, ptr %i
	%31 = add %Nat32 %30, 1
	store %Nat32 %31, ptr %i
	br label %23
32:
	; break_1
	br label %57
33:
	; else_1
	%34 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%35 = load ptr, ptr %34
	store ptr %35, ptr %node
	%36 = sub %Int32 0, %pos
	%37 = icmp slt %Int32 %36, 0
	%38 = sub %Int32 0, %36
	%39 = select %Bool %37, %Int32 %38, %Int32 %36
	%40 = bitcast %Int32 %39 to %Nat32
	%n.2 = sub %Nat32 %40, 1
; if_3
	%41 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%42 = load %Nat32, ptr %41
	%43 = icmp ugt %Nat32 %n.2, %42
	br %Bool %43, label %44, label %46
44:
	; then_3
	ret ptr null
45:
	br label %46
46:
	; endif_3
	store %Nat32 0, ptr %i.2
; while_2
	br label %47
47:
	; again_2
	%48 = load %Nat32, ptr %i.2
	%49 = icmp ult %Nat32 %48, %n.2
	br %Bool %49, label %50, label %56
50:
	; body_2
	%51 = load ptr, ptr %node
	%52 = getelementptr %list_Node, ptr %51, %Int32 0, %Int32 1
	%53 = load ptr, ptr %52
	store ptr %53, ptr %node
	%54 = load %Nat32, ptr %i.2
	%55 = add %Nat32 %54, 1
	store %Nat32 %55, ptr %i.2
	br label %47
56:
	; break_2
	br label %57
57:
	; endif_1
	%58 = load ptr, ptr %node
	ret ptr %58
}

define ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr null
5:
	br label %6
6:
	; endif_0
	%7 = call %Int (ptr, ...) @printf(ptr @.str2, %Int32 %pos)
	%n = call ptr @list_node_get(ptr %list, %Int32 %pos)
; if_1
	%8 = icmp eq ptr %n, null
	br %Bool %8, label %9, label %11
9:
	; then_1
	ret ptr null
10:
	br label %11
11:
	; endif_1
	%nod = call ptr @list_node_prev_get(ptr %n)
; if_2
	%12 = icmp eq ptr %nod, null
	br %Bool %12, label %13, label %15
13:
	; then_2
	ret ptr null
14:
	br label %15
15:
	; endif_2
	call void @list_node_insert_right(ptr %nod, ptr %new_node)
	%16 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%17 = load %Nat32, ptr %16
	%18 = add %Nat32 %17, 1
	store %Nat32 %18, ptr %16
	ret ptr %new_node
}

define ptr @list_node_append(ptr %list, ptr %new_node) {
; if_0
	%1 = icmp eq ptr %list, null
	%2 = icmp eq ptr %new_node, null
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr null
5:
	br label %6
6:
	; endif_0
; if_1
	%7 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%8 = load ptr, ptr %7
	%9 = icmp eq ptr %8, null
	br %Bool %9, label %10, label %12
10:
	; then_1
	%11 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 0
	store ptr %new_node, ptr %11
	br label %15
12:
	; else_1
	%13 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	%14 = load ptr, ptr %13
	call void @list_node_insert_right(ptr %14, ptr %new_node)
	br label %15
15:
	; endif_1
	%16 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 1
	store ptr %new_node, ptr %16
	%17 = getelementptr %list_List, ptr %list, %Int32 0, %Int32 2
	%18 = load %Nat32, ptr %17
	%19 = add %Nat32 %18, 1
	store %Nat32 %19, ptr %17
	ret ptr %new_node
}

define ptr @list_insert(ptr %list, %Int32 %pos, ptr %data) {
	%new_node = call ptr @list_node_create()
; if_0
	%1 = icmp eq ptr %new_node, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%5 = getelementptr %list_Node, ptr %new_node, %Int32 0, %Int32 2
	store ptr %data, ptr %5
	%6 = call ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %new_node)
	ret ptr %6
}

define ptr @list_append(ptr %list, ptr %data) {
; if_0
	%1 = icmp eq ptr %list, null
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret ptr null
3:
	br label %4
4:
	; endif_0
	%new_node = call ptr @list_node_create()
; if_1
	%5 = icmp eq ptr %new_node, null
	br %Bool %5, label %6, label %8
6:
	; then_1
	ret ptr null
7:
	br label %8
8:
	; endif_1
	%9 = getelementptr %list_Node, ptr %new_node, %Int32 0, %Int32 2
	store ptr %data, ptr %9
	%node = call ptr @list_node_append(ptr %list, ptr %new_node)
; if_2
	%10 = icmp eq ptr %node, null
	br %Bool %10, label %11, label %13
11:
	; then_2
	call void @free(ptr %new_node)
	ret ptr null
12:
	br label %13
13:
	; endif_2
	ret ptr %node
}
