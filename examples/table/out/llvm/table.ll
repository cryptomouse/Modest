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

; MODULE: table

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
; from included string
declare ptr @memset(ptr %mem, %Int %c, %SizeT %n)
declare ptr @memcpy(ptr %dst, ptr %src, %SizeT %len)
declare ptr @memmove(ptr %dst, ptr %src, %SizeT %n)
declare %Int @memcmp(ptr %p0, ptr %p1, %SizeT %num)
declare %SizeT @strlen(ptr %s)
declare %Int @strcmp(ptr %s1, ptr %s2)
declare %Int @strncmp(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strcpy(ptr %dst, ptr %src)
declare ptr @strncpy(ptr %dst, ptr %src, %SizeT %n)
declare ptr @strcat(ptr %s1, ptr %s2)
declare ptr @strncat(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strerror(%Int %error)
declare %SizeT @strcspn(ptr %str1, ptr %str2)
; -- end print includes --
; -- print imports 'table' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'table' --
; -- strings --
@.str1 = private constant [2 x i8] [i8 124, i8 0]
@.str2 = private constant [4 x i8] [i8 32, i8 37, i8 115, i8 0]
@.str3 = private constant [2 x i8] [i8 32, i8 0]
@.str4 = private constant [3 x i8] [i8 124, i8 10, i8 0]
@.str5 = private constant [2 x i8] [i8 43, i8 0]
@.str6 = private constant [2 x i8] [i8 45, i8 0]
@.str7 = private constant [3 x i8] [i8 43, i8 10, i8 0]
; -- endstrings --
%table_Row = type [0 x ptr]
%table_Table = type {
	ptr,
	ptr,
	%Nat32,
	%Nat32,
	%Bool
}

define void @table_print(ptr %table) {
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	%.tmp3 = alloca ptr
	%.tmp4 = alloca ptr
	%.tmp5 = alloca ptr
	%.tmp6 = alloca ptr
	%.tmp7 = alloca ptr
	store %Nat32 0, ptr %i
	store %Nat32 0, ptr %j
	%1 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%2 = load %Nat32, ptr %1
	%3 = zext %Nat32 %2 to %Size
	%4 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%5 = load %Nat32, ptr %4
	%6 = zext %Nat32 %5 to %Size
	%7 = mul %Size 1, 1
	%8 = mul %Size %6, 1
	%9 = mul %Size %6, 8
	%10 = mul %Size %3, %8
	%11 = mul %Size %3, %9
	%12 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 1
	%data = load ptr, ptr %12
	%13 = mul %Size 1, 1
	%14 = mul %Size %6, 1
	%15 = mul %Size %6, 8
	%16 = mul %Size %3, %14
	%17 = mul %Size %3, %15
	%18 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%19 = load %Nat32, ptr %18
	%20 = zext %Nat32 %19 to %Size
	%21 = mul %Size %20, 1
	%22 = mul %Size %20, 4
	%sz = alloca %Nat32, %Size %21, align 4
	%23 = mul %Size %20, 1
	%24 = mul %Size %20, 4
	%25 = trunc %Size %24 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %sz, i8 0, %Nat32 %25, i1 0)

	;
	; calculate max length (in chars) of column
	;
; if_0
	%26 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%27 = load ptr, ptr %26
	%28 = icmp ne ptr %27, null
	br %Bool %28, label %29, label %64
29:
	; then_0
	store %Nat32 0, ptr %i
; while_1
	br label %30
30:
	; again_1
	%31 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%32 = load %Nat32, ptr %i
	%33 = load %Nat32, ptr %31
	%34 = icmp ult %Nat32 %32, %33
	br %Bool %34, label %35, label %63
35:
	; body_1
	%36 = call ptr @llvm.stacksave()
	store ptr %36, ptr %.tmp3
	%37 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%38 = load ptr, ptr %37
	%39 = load %Nat32, ptr %i
	%40 = bitcast %Nat32 %39 to %Nat32
	%41 = getelementptr %table_Row, ptr %38, %Int32 0, %Nat32 %40
	%42 = load ptr, ptr %41
	%43 = call %SizeT @strlen(ptr %42)
	%len = trunc %SizeT %43 to %Nat32
; if_1
	%44 = load %Nat32, ptr %i
	%45 = zext %Nat32 %44 to %Size
	%46 = mul %Size %45, 1
	%47 = add %Size 0, %46
	%48 = trunc %Size %47 to %Nat32
	%49 = getelementptr %Nat32, ptr %sz, %Nat32 %48
	%50 = load %Nat32, ptr %49
	%51 = icmp ugt %Nat32 %len, %50
	br %Bool %51, label %52, label %59
52:
	; then_1
	%53 = load %Nat32, ptr %i
	%54 = zext %Nat32 %53 to %Size
	%55 = mul %Size %54, 1
	%56 = add %Size 0, %55
	%57 = trunc %Size %56 to %Nat32
	%58 = getelementptr %Nat32, ptr %sz, %Nat32 %57
	store %Nat32 %len, ptr %58
	br label %59
59:
	; endif_1
	%60 = load %Nat32, ptr %i
	%61 = add %Nat32 %60, 1
	store %Nat32 %61, ptr %i
	%62 = load ptr, ptr %.tmp3
	call void @llvm.stackrestore(ptr %62)
	br label %30
63:
	; break_1
	br label %64
64:
	; endif_0
	store %Nat32 0, ptr %i
; while_2
	br label %65
65:
	; again_2
	%66 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%67 = load %Nat32, ptr %i
	%68 = load %Nat32, ptr %66
	%69 = icmp ult %Nat32 %67, %68
	br %Bool %69, label %70, label %118
70:
	; body_2
	%71 = call ptr @llvm.stacksave()
	store ptr %71, ptr %.tmp4
	store %Nat32 0, ptr %j
; while_3
	br label %72
72:
	; again_3
	%73 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%74 = load %Nat32, ptr %j
	%75 = load %Nat32, ptr %73
	%76 = icmp ult %Nat32 %74, %75
	br %Bool %76, label %77, label %114
77:
	; body_3
	%78 = call ptr @llvm.stacksave()
	store ptr %78, ptr %.tmp5
	%79 = load %Nat32, ptr %i
	%80 = load %Nat32, ptr %j
	%81 = zext %Nat32 %79 to %Size
	%82 = mul %Size 1, 1
	%83 = mul %Size %6, 1
	%84 = mul %Size %6, 8
	%85 = mul %Size %81, %83
	%86 = add %Size 0, %85
	%87 = zext %Nat32 %80 to %Size
	%88 = mul %Size 1, 1
	%89 = mul %Size %87, 1
	%90 = add %Size %86, %89
	%91 = trunc %Size %90 to %Nat32
	%92 = getelementptr ptr, ptr %data, %Nat32 %91
	%93 = load ptr, ptr %92
	%94 = call %SizeT @strlen(ptr %93)
	%len.2 = trunc %SizeT %94 to %Nat32
; if_2
	%95 = load %Nat32, ptr %j
	%96 = zext %Nat32 %95 to %Size
	%97 = mul %Size %96, 1
	%98 = add %Size 0, %97
	%99 = trunc %Size %98 to %Nat32
	%100 = getelementptr %Nat32, ptr %sz, %Nat32 %99
	%101 = load %Nat32, ptr %100
	%102 = icmp ugt %Nat32 %len.2, %101
	br %Bool %102, label %103, label %110
103:
	; then_2
	%104 = load %Nat32, ptr %j
	%105 = zext %Nat32 %104 to %Size
	%106 = mul %Size %105, 1
	%107 = add %Size 0, %106
	%108 = trunc %Size %107 to %Nat32
	%109 = getelementptr %Nat32, ptr %sz, %Nat32 %108
	store %Nat32 %len.2, ptr %109
	br label %110
110:
	; endif_2
	%111 = load %Nat32, ptr %j
	%112 = add %Nat32 %111, 1
	store %Nat32 %112, ptr %j
	%113 = load ptr, ptr %.tmp5
	call void @llvm.stackrestore(ptr %113)
	br label %72
114:
	; break_3
	%115 = load %Nat32, ptr %i
	%116 = add %Nat32 %115, 1
	store %Nat32 %116, ptr %i
	%117 = load ptr, ptr %.tmp4
	call void @llvm.stackrestore(ptr %117)
	br label %65
118:
	; break_2
	store %Nat32 0, ptr %i
; while_4
	br label %119
119:
	; again_4
	%120 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%121 = load %Nat32, ptr %i
	%122 = load %Nat32, ptr %120
	%123 = icmp ult %Nat32 %121, %122
	br %Bool %123, label %124, label %143
124:
	; body_4
	%125 = call ptr @llvm.stacksave()
	store ptr %125, ptr %.tmp6
	%126 = load %Nat32, ptr %i
	%127 = zext %Nat32 %126 to %Size
	%128 = mul %Size %127, 1
	%129 = add %Size 0, %128
	%130 = trunc %Size %129 to %Nat32
	%131 = getelementptr %Nat32, ptr %sz, %Nat32 %130
	%132 = load %Nat32, ptr %i
	%133 = zext %Nat32 %132 to %Size
	%134 = mul %Size %133, 1
	%135 = add %Size 0, %134
	%136 = trunc %Size %135 to %Nat32
	%137 = getelementptr %Nat32, ptr %sz, %Nat32 %136
	%138 = load %Nat32, ptr %137
	%139 = add %Nat32 %138, 2
	store %Nat32 %139, ptr %131
	%140 = load %Nat32, ptr %i
	%141 = add %Nat32 %140, 1
	store %Nat32 %141, ptr %i
	%142 = load ptr, ptr %.tmp6
	call void @llvm.stackrestore(ptr %142)
	br label %119
143:
	; break_4

	;
	; print table
	;
	%144 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%145 = load %Nat32, ptr %144
	call void @separator(ptr %sz, %Nat32 %145)
; if_3
	%146 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%147 = load ptr, ptr %146
	%148 = icmp ne ptr %147, null
	br %Bool %148, label %149, label %156
149:
	; then_3
	%150 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%151 = load ptr, ptr %150
	%152 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%153 = load %Nat32, ptr %152
	call void @printRow(ptr %151, ptr %sz, %Nat32 %153)
	%154 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%155 = load %Nat32, ptr %154
	call void @separator(ptr %sz, %Nat32 %155)
	br label %156
156:
	; endif_3
	store %Nat32 0, ptr %i
; while_5
	br label %157
157:
	; again_5
	%158 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%159 = load %Nat32, ptr %i
	%160 = load %Nat32, ptr %158
	%161 = icmp ult %Nat32 %159, %160
	br %Bool %161, label %162, label %190
162:
	; body_5
	%163 = call ptr @llvm.stacksave()
	store ptr %163, ptr %.tmp7
	%164 = load %Nat32, ptr %i
	%165 = zext %Nat32 %164 to %Size
	%166 = mul %Size 1, 1
	%167 = mul %Size %6, 1
	%168 = mul %Size %6, 8
	%169 = mul %Size %165, %167
	%170 = add %Size 0, %169
	%171 = trunc %Size %170 to %Nat32
	%172 = getelementptr ptr, ptr %data, %Nat32 %171
	%173 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%174 = load %Nat32, ptr %173
	call void @printRow(ptr %172, ptr %sz, %Nat32 %174)
; if_4
	%175 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 4
	%176 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%177 = load %Nat32, ptr %176
	%178 = sub %Nat32 %177, 1
	%179 = load %Nat32, ptr %i
	%180 = icmp ult %Nat32 %179, %178
	%181 = load %Bool, ptr %175
	%182 = and %Bool %181, %180
	br %Bool %182, label %183, label %186
183:
	; then_4
	%184 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%185 = load %Nat32, ptr %184
	call void @separator(ptr %sz, %Nat32 %185)
	br label %186
186:
	; endif_4
	%187 = load %Nat32, ptr %i
	%188 = add %Nat32 %187, 1
	store %Nat32 %188, ptr %i
	%189 = load ptr, ptr %.tmp7
	call void @llvm.stackrestore(ptr %189)
	br label %157
190:
	; break_5
	%191 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%192 = load %Nat32, ptr %191
	call void @separator(ptr %sz, %Nat32 %192)
	ret void
}

define internal void @printRow(ptr %raw_row, ptr %sz, %Nat32 %nCols) {
	%j = alloca %Nat32, align 4
	%.tmp2 = alloca ptr
	%len = alloca %Nat32, align 4
	%k = alloca %Nat32, align 4
	%.tmp5 = alloca ptr
	%1 = zext %Nat32 %nCols to %Size
	%2 = mul %Size 1, 1
	%3 = mul %Size %1, 1
	%4 = mul %Size %1, 8
	%5 = mul %Size 1, 1
	%6 = mul %Size %1, 1
	%7 = mul %Size %1, 8
	store %Nat32 0, ptr %j
; while_1
	br label %8
8:
	; again_1
	%9 = load %Nat32, ptr %j
	%10 = icmp ult %Nat32 %9, %nCols
	br %Bool %10, label %11, label %50
11:
	; body_1
	%12 = call ptr @llvm.stacksave()
	store ptr %12, ptr %.tmp2
	%13 = call %Int (ptr, ...) @printf(ptr @.str1)
	%14 = load %Nat32, ptr %j
	%15 = zext %Nat32 %14 to %Size
	%16 = mul %Size 1, 1
	%17 = mul %Size %15, 1
	%18 = add %Size 0, %17
	%19 = trunc %Size %18 to %Nat32
	%20 = getelementptr ptr, ptr %raw_row, %Nat32 %19
	%s = load ptr, ptr %20
	%21 = call %SizeT @strlen(ptr %s)
	%22 = trunc %SizeT %21 to %Nat32
	store %Nat32 %22, ptr %len
; if_0
	%23 = getelementptr %Str8, ptr %s, %Int32 0, %Int32 0
	%24 = load %Char8, ptr %23
	%25 = icmp ne %Char8 %24, 0
	br %Bool %25, label %26, label %30
26:
	; then_0
	%27 = load %Nat32, ptr %len
	%28 = add %Nat32 %27, 1
	store %Nat32 %28, ptr %len
	%29 = call %Int (ptr, ...) @printf(ptr @.str2, ptr %s)
	br label %30
30:
	; endif_0
	store %Nat32 0, ptr %k
; while_2
	br label %31
31:
	; again_2
	%32 = load %Nat32, ptr %j
	%33 = bitcast %Nat32 %32 to %Nat32
	%34 = getelementptr [0 x %Nat32], ptr %sz, %Int32 0, %Nat32 %33
	%35 = load %Nat32, ptr %34
	%36 = load %Nat32, ptr %len
	%37 = sub %Nat32 %35, %36
	%38 = load %Nat32, ptr %k
	%39 = icmp ult %Nat32 %38, %37
	br %Bool %39, label %40, label %46
40:
	; body_2
	%41 = call ptr @llvm.stacksave()
	store ptr %41, ptr %.tmp5
	%42 = call %Int (ptr, ...) @printf(ptr @.str3)
	%43 = load %Nat32, ptr %k
	%44 = add %Nat32 %43, 1
	store %Nat32 %44, ptr %k
	%45 = load ptr, ptr %.tmp5
	call void @llvm.stackrestore(ptr %45)
	br label %31
46:
	; break_2
	%47 = load %Nat32, ptr %j
	%48 = add %Nat32 %47, 1
	store %Nat32 %48, ptr %j
	%49 = load ptr, ptr %.tmp2
	call void @llvm.stackrestore(ptr %49)
	br label %8
50:
	; break_1
	%51 = call %Int (ptr, ...) @printf(ptr @.str4)
	ret void
}

define internal void @separator(ptr %sz, %Nat32 %n) {
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	store %Nat32 0, ptr %i
; while_1
	br label %1
1:
	; again_1
	%2 = load %Nat32, ptr %i
	%3 = icmp ult %Nat32 %2, %n
	br %Bool %3, label %4, label %20
4:
	; body_1
	%5 = call %Int (ptr, ...) @printf(ptr @.str5)
	store %Nat32 0, ptr %j
; while_2
	br label %6
6:
	; again_2
	%7 = load %Nat32, ptr %i
	%8 = bitcast %Nat32 %7 to %Nat32
	%9 = getelementptr [0 x %Nat32], ptr %sz, %Int32 0, %Nat32 %8
	%10 = load %Nat32, ptr %j
	%11 = load %Nat32, ptr %9
	%12 = icmp ult %Nat32 %10, %11
	br %Bool %12, label %13, label %17
13:
	; body_2
	%14 = call %Int (ptr, ...) @printf(ptr @.str6)
	%15 = load %Nat32, ptr %j
	%16 = add %Nat32 %15, 1
	store %Nat32 %16, ptr %j
	br label %6
17:
	; break_2
	%18 = load %Nat32, ptr %i
	%19 = add %Nat32 %18, 1
	store %Nat32 %19, ptr %i
	br label %1
20:
	; break_1
	%21 = call %Int (ptr, ...) @printf(ptr @.str7)
	ret void
}
